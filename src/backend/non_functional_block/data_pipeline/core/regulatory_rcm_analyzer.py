"""
RegulatoryRcmAnalyzer - Integration class for Regulatory document RCM generation in data pipeline
Adapted from RCM-POC/backend/regulatory_analyzer.py for use with StateDB manager
"""

import logging
import time
import json
import hashlib
import re
from typing import List, Dict, Any
from json import JSONDecodeError
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.rcm_common_prompt_runner import CommonPromptExecutor
from src.backend.core.rcm_analyzer_base import RcmAnalyzer
from src.backend.non_functional_block.data_pipeline.core.json_schemas import (
    RegulationsExtractionResponse,
    RegulatoryProcessItem,
    RegulatoryProcessExtractionResponse,
    RiskExtractionItem,
    RiskExtractionResponse,
    RAGControlGenerationResponse,
    EnhancedMetadataResponse
)
from backend.non_functional_block.data_pipeline.core.rcm_utils import (
    JsonResponseParser,
    ResponseCache
)

logger = logger.bind(phase = "data_ingestion")

class RegulatoryRcmAnalyzer(RcmAnalyzer):
    """
    Integration class for regulatory document RCM generation using RAG approach.
    Uses page-by-page processing with multi-page context retrieval.

    Key differences from SOPRcmAnalyzer:
    - Extract processes → Extract risks → Generate controls (RAG) → Generate checklists
    - Multi-page context for enhanced control generation
    - Caching mechanism for performance
    - Enhanced metadata with automation_level, KPIs, effectiveness measures
    """

    def __init__(self, generator, content, config, prompts, statedb_manager=None, metadata=None):
        """
        Initialize RegulatoryRcmAnalyzer with database integration support.

        Args:
            generator: LLM generator instance
            content: Document content (not used when using database)
            config: Configuration dictionary
            prompts: Prompts dictionary (textdb/graphdb structure)
            statedb_manager: StateDB manager instance for database access
            metadata: Metadata dictionary containing document 'id'
        """
        self.generator = generator
        self.content = content
        self.config = config
        self.prompts = prompts
        self.statedb_manager = statedb_manager
        self.metadata = metadata
        self.max_workers = config.get('RCM_CONFIGURATION', {}).get('MAX_WORKERS', 10)
        self.cache = ResponseCache(max_size=1000) 
        self.page_texts = {}  # For storing page texts for RAG context
        self.max_workers = config.get('MAX_WORKERS', 3) if isinstance(config, dict) else 3

        self.prompt_executor = CommonPromptExecutor(self.generator, self.prompts,self.config)

    def get_page_text_by_page(self, doc_id=None, statedb_manager=None):
        """
        Retrieve page-by-page text from the database.

        Args:
            doc_id: Document ID (optional, uses self.metadata['id'] if not provided)
            statedb_manager: StateDB manager (optional, uses self.statedb_manager if not provided)

        Returns:
            List[Dict]: [
                {'text': 'page 1 content...', 'page_number': 1},
                {'text': 'page 2 content...', 'page_number': 2},
                ...
            ]
        """
        if statedb_manager is None:
            statedb_manager = self.statedb_manager

        if statedb_manager is None:
            logger.error("No statedb_manager provided")
            return []

        if doc_id is None and self.metadata:
            doc_id = self.metadata.get('id')

        if doc_id is None:
            logger.error("No document ID provided")
            return []

        try:
            # Get page count from docmeta table
            page_count_query = f"""SELECT count(*) FROM docmeta
                                  WHERE id LIKE '{doc_id}-%' AND meta->>'doc_type'='page';"""
            page_count_result = statedb_manager.text_db.execute_query(page_count_query)

            if not page_count_result or len(page_count_result) == 0:
                logger.warning(f"No pages found for document ID: {doc_id}")
                return []

            page_count = page_count_result[0]['count']
            logger.info(f"Found {page_count} pages for document: {doc_id}")

            # OPTIMIZED: Retrieve text for all pages in a single batch query
            page_data_list = []
            page_ids = [f"'{doc_id}-{i}'" for i in range(page_count)]
            batch_query = f"SELECT id, text FROM doctext WHERE id IN ({','.join(page_ids)});"

            text_results = statedb_manager.text_db.execute_query(batch_query)

            # Create a dictionary for O(1) lookup
            text_dict = {result['id']: result['text'] for result in text_results}

            # Build page data list maintaining order
            for i in range(page_count):
                page_id = f"{doc_id}-{i}"
                if page_id in text_dict:
                    page_text = text_dict[page_id]
                    page_data_list.append({
                        'text': page_text,
                        'page_number': i + 1  # 1-indexed for user display
                    })
                    self.page_texts[i + 1] = page_text
                else:
                    logger.warning(f"No text found for page {i} of document {doc_id}")

            return page_data_list

        except Exception as e:
            logger.error(f"Error retrieving page texts for document {doc_id}: {e}")
            return []

    def _get_cache_key(self, request_type: str = None, **kwargs) -> str:
        """Generate a cache key for the request"""
        key_data = f"{request_type}:" + ":".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
        return hashlib.md5(key_data.encode()).hexdigest()

    def _cached_generate(self, cache_key: str, request: str) -> Any:
        """Generate response with caching using LRU cache"""
        cached_response = self.cache.get(cache_key)
        if cached_response is not None:
            logger.info(f"Cache hit for {cache_key}")
            return cached_response

        response = self.generator.generate_response(request, feature="CHECKLIST_CREATION")
        self.cache.set(cache_key, response)
        return response

    def extract_json_from_response(self, text: str) -> str:
        """Extract JSON content from AI response - delegates to shared utility"""
        return JsonResponseParser.extract_json_from_response(text)

    def safe_loads_json(self, raw: str, label: str) -> List[Dict]:
        """Parse JSON response as array - delegates to shared utility"""
        return JsonResponseParser.safe_parse_json_array(raw, label)


    def safe_load_json(self, raw: str, label: str) -> Dict[str, Any]:
        """Parse control description JSON response - delegates to shared utility with post-processing"""
        default_response = {
            "control_description_steps": [],
            "control_title": "",
        }

        obj = JsonResponseParser.safe_parse_json_object(raw, label, default_response)

        if obj == default_response:
            return default_response

        # Post-process for control description format
        steps = obj.get("control_description_steps", [])
        if not isinstance(steps, list):
            steps = [steps] if steps else []

        formatted_steps = []
        for step in steps:
            if isinstance(step, dict):
                formatted_steps.append({"step": step.get("step", str(step))})
            else:
                formatted_steps.append({"step": str(step)})

        return {
            "control_description_steps": formatted_steps,
            "control_title": obj.get("control_title", ""),
        }
    def _get_multi_page_context(self, current_page: int) -> Dict[str, str]:
        """
        Get the previous page, current page, and next page text for enhanced context.

        Args:
            current_page: The current page number

        Returns:
            Dictionary with 'previous_page', 'current_page', 'next_page' text
        """
        previous_page = current_page - 1 if current_page > 1 else None
        next_page = current_page + 1 if current_page < len(self.page_texts) else None

        context = {
            'previous_page': self.page_texts.get(previous_page, "") if previous_page else "",
            'current_page': self.page_texts.get(current_page, ""),
            'next_page': self.page_texts.get(next_page, "") if next_page else "",
            'previous_page_no': previous_page,
            'current_page_no': current_page,
            'next_page_no': next_page
        }

        return context

    def extract_regulations(self, text: str) -> str:
        """Extract regulations as a JSON-formatted string using regulations_prompt"""
        if not text.strip():
            return "[]"  # Return empty JSON array if no text

        try:
            # Get regulations prompt from prompts['textdb']
            regulations_prompt_template = self.prompts.get('textdb', {}).get('regulations_prompt', None)

            if regulations_prompt_template is None:
                logger.warning("regulations_prompt not found in prompts, skipping regulations extraction")
                return "[]"

            # Format the prompt with document text
            if hasattr(regulations_prompt_template, 'format'):
                req = regulations_prompt_template.format(document_text=text,schema=json.dumps(RegulationsExtractionResponse.model_json_schema()))
            elif isinstance(regulations_prompt_template, str):
                req = regulations_prompt_template.replace('{document_text}', text,schema=json.dumps(RegulationsExtractionResponse.model_json_schema()))
            else:
                logger.error(f"Unexpected prompt format: {type(regulations_prompt_template)}")
                return "[]"

            # Use retry logic for generation and validation
            validated = self.generate_and_validate_with_retries(
                req,
                RegulationsExtractionResponse,
                "RegulationsExtraction"
            )

            if validated:
                # RootModel[List[str]] returns list directly
                regulations_json = json.dumps(validated)
            else:
                print(f"⚠️ Falling back to extract_json_from_response after retry failures", flush=True)
                resp = self.generator.generate_response(req, response_format='json', feature="CHECKLIST_CREATION")
                regulations_json = self.extract_json_from_response(resp)

            return regulations_json

        except Exception as e:
            logger.error(f"Error extracting regulations: {e}")
            return "[]"

    def _extract_processes_from_text(self, text: str, page_number: int = None) -> List[Dict]:
        """
        Extract processes and subprocesses from a single page's text using enhanced prompts.
        This is the core extraction method that processes individual page text.
        """
        if not text.strip():
            return []

        try:
            # Step 1: Extract regulations as JSON string
            regulations_json = self.extract_regulations(text)

            # Step 2: Extract processes using process_extraction_prompt
            process_prompt_template = self.prompts.get('textdb', {}).get('process_extraction_prompt', None)

            if process_prompt_template is None:
                logger.error("process_extraction_prompt not found in prompts")
                return []

            # Format the prompt with document text and regulations
            if hasattr(process_prompt_template, 'format'):
                process_req = process_prompt_template.format(
                    document_text=text,
                    regulations_json=regulations_json,
                    schema=json.dumps(RegulatoryProcessExtractionResponse.model_json_schema())
                )
            elif isinstance(process_prompt_template, str):
                process_req = process_prompt_template.replace('{document_text}', text).replace('{regulations_json}', regulations_json).replace('{schema}', json.dumps(RegulatoryProcessExtractionResponse.model_json_schema()))
            else:
                logger.error(f"Unexpected prompt format: {type(process_prompt_template)}")
                return []

            # Add page context to the request if available
            if page_number:
                process_req += f"\n\n**Note: This content is from page {page_number} of the document.**"

            # Use retry logic for generation and validation
            validated_processes = self.generate_and_validate_with_retries(
                process_req,
                RegulatoryProcessExtractionResponse,
                f"Processes_Page_{page_number or 'Unknown'}"
            )

            if validated_processes:
                processes_data = [validated_processes] if not isinstance(validated_processes, list) else validated_processes
            else:
                print(f"⚠️ Falling back to safe_loads_json after retry failures", flush=True)
                process_resp = self.generator.generate_response(process_req, response_format='json', feature="CHECKLIST_CREATION")
                processes_data = self.safe_loads_json(process_resp, f"Processes_Page_{page_number or 'Unknown'}")

            if processes_data:
                # Enhance process data with additional context
                enhanced_processes = []
                for proc in processes_data:
                    enhanced_proc = {
                        'process_name': proc.get('process_name', ''),
                        'subprocess_name': proc.get('subprocess_name', []),
                        'description': proc.get('description', ''),
                        'systems_mandate': proc.get('systems_mandate', []),
                        'responsible_entities': proc.get('responsible_entities', []),
                        'key_compliance_activities': proc.get('key_compliance_activities', []),
                        'documentation_required': proc.get('documentation_required', []),
                        'timelines': proc.get('timelines', []),
                        'page_content': text,  # Include page-specific text
                        'page_number': page_number,
                        'original_data': proc,
                        'regulations_json': regulations_json  # Include regulations context
                    }
                    enhanced_processes.append(enhanced_proc)

                return enhanced_processes
            else:
                return []

        except Exception as e:
            logger.error(f"Error extracting processes from page {page_number}: {e}")
            return []

    def extract_all_processes(self, doc_id=None, statedb_manager=None) -> List[Dict]:
        """
        Extract processes from every page of the document from database
        and merge them into a single list with deduplication.
        """
        # Get all pages from database
        page_data_list = self.get_page_text_by_page(doc_id=doc_id, statedb_manager=statedb_manager)

        if not page_data_list:
            logger.warning("No pages retrieved from database")
            return []

        print(f"📑 Processing {len(page_data_list)} pages for regulatory document")

        merged: List[Dict] = []

        # Track seen processes to avoid duplicates
        seen_processes = set()

        for page_data in page_data_list:
            page_num = page_data['page_number']
            text = page_data['text']

            print(f"🔍 Processing page {page_num}/{len(page_data_list)}, text length: {len(text)}")

            if text.strip():
                processes = self._extract_processes_from_text(text, page_number=page_num)
                print(f"➡️  Page {page_num}: extracted {len(processes)} processes")

                for proc in processes:
                    # Create a unique key for deduplication
                    process_value = proc.get('process_name', '')
                    subprocess_value = proc.get('subprocess_name', [])

                    proc_key = (
                        process_value.lower().strip(),
                        str(subprocess_value).lower().strip()
                    )

                    if proc_key not in seen_processes and proc_key[0]:  # Skip empty processes
                        # Add page number for tracking
                        proc['source_page'] = page_num
                        merged.append(proc)
                        seen_processes.add(proc_key)
                        print(f"📄 Added process from page {page_num}: {process_value[:50]}...")
                    else:
                        if not proc_key[0]:
                            print(f"⚠️  Skipped empty process from page {page_num}")
                        else:
                            print(f"⚠️  Skipped duplicate process from page {page_num}: {process_value[:50]}...")
            else:
                logger.info(f"➡️  Page {page_num}: no text content, skipping")

        logger.info(f"✅ Merged total processes: {len(merged)} items (deduplicated)")
        return merged

    def extract_risks_from_processes(self, processes: List[Dict]) -> List[Dict]:
        """Extract risk type and risk description from processes using enhanced prompts"""
        logger.info("⚠️ Extracting risks from processes with enhanced analysis...")

        risk_data = []

        for process in processes:
            # Create comprehensive process info for enhanced risk analysis
            process_info = {
                'process_name': process.get('process_name', ''),
                'subprocess_name': process.get('subprocess_name', []),
                'description': process.get('description', ''),
                'systems_mandate': process.get('systems_mandate', []),
                'responsible_entities': process.get('responsible_entities', []),
                'key_compliance_activities': process.get('key_compliance_activities', []),
                'documentation_required': process.get('documentation_required', []),
                'timelines': process.get('timelines', []),
                'page': process.get('page_content', [])
            }

            # Get risk extraction prompt
            risk_prompt_template = self.prompts.get('textdb', {}).get('risk_extraction_prompt', None)

            if risk_prompt_template is None:
                logger.error("risk_extraction_prompt not found in prompts")
                continue

            # Format the prompt with process info
            if hasattr(risk_prompt_template, 'format'):
                risk_req = risk_prompt_template.format(
                    process_info=json.dumps(process_info, ensure_ascii=False, indent=2),
                    schema=json.dumps(RiskExtractionResponse.model_json_schema())
                )
            elif isinstance(risk_prompt_template, str):
                risk_req = risk_prompt_template.replace(
                    '{process_info}',
                    json.dumps(process_info, ensure_ascii=False, indent=2)
                ).replace('{schema}', json.dumps(RiskExtractionResponse.model_json_schema()))
            else:
                logger.error(f"Unexpected prompt format: {type(risk_prompt_template)}")
                continue

            # Use retry logic for generation and validation
            validated_risks = self.generate_and_validate_with_retries(
                risk_req,
                RiskExtractionResponse,
                f"Enhanced_Risks_for_{process_info['process_name']}"
            )

            if validated_risks:
                risks = [validated_risks] if not isinstance(validated_risks, list) else validated_risks
            else:
                print(f"⚠️ Falling back to safe_loads_json after retry failures", flush=True)
                risk_resp = self.generator.generate_response(risk_req, response_format='json', feature="CHECKLIST_CREATION")
                risks = self.safe_loads_json(risk_resp, f"Enhanced_Risks_for_{process_info['process_name']}")

            # Enhance risks with original process data
            for risk in risks:
                enhanced_risk = {
                    **risk,
                    'original_process': process,
                    'process_content': process.get('content', ''),
                    'systems_context': process.get('systems_mandate', []),
                    'roles_context': process.get('responsible_entities', [])
                }
                risk_data.append(enhanced_risk)

        logger.info(f"✅ Extracted {len(risk_data)} risks with enhanced context.")
        return risk_data

    def generate_controls(self, risk_data: List[Dict], processes: List[Dict]) -> Dict:
        """Generate controls using RAG approach with adjacent context retrieval"""

        logger.info("⚙️ Generating controls with RAG context...")

        controls_map = {}

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_risk = {}

            for risk in risk_data:
                # Create search query from risk information
                search_query = f"""
                Risk Type: {risk.get('risk_type', '')}
                Risk Description: {risk.get('risk_description', '')}
                Process_nam: {risk.get('process_name', '')}
                Subprocess_name: {risk.get('subprocess_name', '')}
                """

                # Submit control generation task
                future = executor.submit(
                    self._generate_single_control,
                    risk,
                    search_query
                )
                future_to_risk[future] = risk

            # Collect results
            for future in as_completed(future_to_risk):
                risk = future_to_risk[future]
                try:
                    control = future.result()

                    # Use process and subprocess as key
                    subprocess = risk.get('subprocess_name', '')
                    if isinstance(subprocess, list):
                        subprocess = tuple(subprocess)
                    key = (risk.get('process_name', ''), subprocess)

                    if key not in controls_map:
                        controls_map[key] = []
                    controls_map[key].append(control)

                except Exception as exc:
                    logger.error(f'Control generation failed for risk {risk}: {exc}')
                    # Add default control
                    subprocess = risk.get('subprocess_name', '')
                    if isinstance(subprocess, list):
                        subprocess = tuple(subprocess)
                    key = (risk.get('process_name', ''), subprocess)
                    if key not in controls_map:
                        controls_map[key] = []
                    controls_map[key].append(self._get_default_control_description())

        logger.info(f"✅ Generated controls for {len(controls_map)} process groups")
        return controls_map

    def _generate_single_control(self, risk: Dict, search_query: str) -> Dict:
        """Generate a single control using enhanced RAG context and prompts with multi-page context"""
        try:
            # Get the source page number from the risk
            source_page = risk.get("original_process", {}).get("source_page", risk.get("original_process", {}).get("page_number"))

            if source_page is None:
                print("⚠️ No source page found, using current page content only")
                multi_page_context = {
                    'previous_page': "",
                    'current_page': risk.get("original_process", {}).get("page_content", ""),
                    'next_page': "",
                    'previous_page_no': None,
                    'current_page_no': "Unknown",
                    'next_page_no': None
                }
            else:
                # Get multi-page context
                multi_page_context = self._get_multi_page_context(source_page)
                print(f"🔍 Retrieved multi-page context for page {source_page}")

            # Prepare risk information dictionary for the enhanced prompt
            risk_info = {
                'process_name': risk.get('process_name', ''),
                'subprocess_name': risk.get('subprocess_name', ''),
                'risk_type': risk.get('risk_type', ''),
                'risk_description': risk.get('risk_description', ''),
                'source_page_no': source_page,
            }

            # Get RAG control generation prompt
            control_prompt_template = self.prompts.get('textdb', {}).get('ragulatory_control_generation_prompt', None)

            if control_prompt_template is None:
                logger.warning("ragulatory_control_generation_prompt not found, using fallback")
                return self._get_default_control_description()

            # Format the prompt with risk info and multi-page context
            if hasattr(control_prompt_template, 'format'):

                # Flatten risk info
                desc_req = control_prompt_template.format(
                    risk_info_process=risk_info.get("process_name", ""),
                    risk_info_subprocess=risk_info.get("subprocess_name", ""),
                    risk_info_risk_type=risk_info.get("risk_type", ""),
                    risk_info_risk_description=risk_info.get("risk_description", ""),
                    risk_info_source_page_no=risk_info.get("source_page_no", ""),

                    # Flatten multi_page_context
                    multi_page_context_previous_page_no=multi_page_context.get("previous_page_no", ""),
                    multi_page_context_previous_page=multi_page_context.get("previous_page", ""),
                    multi_page_context_current_page_no=multi_page_context.get("current_page_no", ""),
                    multi_page_context_current_page=multi_page_context.get("current_page", ""),
                    multi_page_context_next_page_no=multi_page_context.get("next_page_no", ""),
                    multi_page_context_next_page=multi_page_context.get("next_page", ""),
                    schema=json.dumps(RAGControlGenerationResponse.model_json_schema())
                )
            elif isinstance(control_prompt_template, str):
                # Manual fallback formatting for simple string templates
                # Replace each flat variable one by one

                replacements = {
                    "{risk_info_process}": risk_info.get("process_name", ""),
                    "{risk_info_subprocess}": json.dumps(risk_info.get("subprocess_name", "")),
                    "{risk_info_risk_type}": risk_info.get("risk_type", ""),
                    "{risk_info_risk_description}": risk_info.get("risk_description", ""),
                    "{risk_info_source_page_no}": str(risk_info.get("source_page_no", "")),

                    "{multi_page_context_previous_page_no}": str(multi_page_context.get("previous_page_no", "")),
                    "{multi_page_context_previous_page}": multi_page_context.get("previous_page", ""),
                    "{multi_page_context_current_page_no}": str(multi_page_context.get("current_page_no", "")),
                    "{multi_page_context_current_page}": multi_page_context.get("current_page", ""),
                    "{multi_page_context_next_page_no}": str(multi_page_context.get("next_page_no", "")),
                    "{multi_page_context_next_page}": multi_page_context.get("next_page", ""),
                    "{schema}": json.dumps(RAGControlGenerationResponse.model_json_schema())
                }

                desc_req = control_prompt_template
                for key, val in replacements.items():
                    desc_req = desc_req.replace(key, val)
            else:
                logger.error(f"Unexpected prompt format: {type(control_prompt_template)}")
                return self._get_default_control_description()

            # Use retry logic for generation and validation
            validated_control = self.generate_and_validate_with_retries(
                desc_req,
                RAGControlGenerationResponse,
                "RAG_Control_Generation"
            )

            if validated_control:
                control_desc = self._parse_enhanced_control_description(json.dumps(validated_control))
            else:
                print(f"⚠️ Falling back to _parse_enhanced_control_description after retry failures", flush=True)
                desc_resp = self.generator.generate_response(desc_req, response_format='json', feature="CHECKLIST_CREATION")
                control_desc = self._parse_enhanced_control_description(desc_resp)

            # Use enhanced metadata extraction with risk context
            control_desc_text = self._format_control_description_for_metadata(control_desc)
            risk_context = f"""
            Risk Type: {risk.get('risk_type', '')}
            Risk Description: {risk.get('risk_description', '')}
            Process Context: {risk.get('process_name', '')} - {risk.get('subprocess_name', '')}
            """

            # Get enhanced metadata prompt
            metadata_prompt_template = self.prompts.get('textdb', {}).get('enhanced_metadata_prompt', None)

            if metadata_prompt_template:
                if hasattr(metadata_prompt_template, 'format'):
                    meta_req = metadata_prompt_template.format(
                        control_description=control_desc_text,
                        risk_context=risk_context,
                        schema=json.dumps(EnhancedMetadataResponse.model_json_schema())
                    )
                elif isinstance(metadata_prompt_template, str):
                    meta_req = metadata_prompt_template.replace(
                        '{control_description}', control_desc_text
                    ).replace('{risk_context}', risk_context).replace('{schema}', json.dumps(EnhancedMetadataResponse.model_json_schema()))
                else:
                    meta_req = None

                if meta_req:
                    # Use retry logic for generation and validation
                    validated_metadata = self.generate_and_validate_with_retries(
                        meta_req,
                        EnhancedMetadataResponse,
                        "Enhanced_Metadata"
                    )

                    if validated_metadata:
                        metadata = self._parse_enhanced_control_metadata(json.dumps(validated_metadata))
                    else:
                        print(f"⚠️ Falling back to _parse_enhanced_control_metadata after retry failures", flush=True)
                        meta_resp = self.generator.generate_response(meta_req, response_format='json', feature="CHECKLIST_CREATION")
                        metadata = self._parse_enhanced_control_metadata(meta_resp)
                else:
                    metadata = self._get_default_enhanced_metadata()
            else:
                metadata = self._get_default_enhanced_metadata()

            # Merge control with enhanced metadata
            final_control = self._merge_enhanced_control_with_metadata(control_desc, metadata)

            return final_control

        except Exception as e:
            logger.error(f"Error in enhanced RAG control generation: {e}")
            return self._get_default_control_description()

    def _parse_enhanced_control_description(self, desc_resp: str) -> Dict:
        """Parse enhanced control description response with additional fields"""
        desc_data = self.safe_load_json(desc_resp, "EnhancedControlDescription")

        # Convert simple strings to step format
        steps = desc_data.get("control_description_steps", [])
        formatted_steps = []
        for step in steps:
            if isinstance(step, str):
                formatted_steps.append({"step": step})
            elif isinstance(step, dict):
                formatted_steps.append({"step": step.get("step", str(step))})
            else:
                formatted_steps.append({"step": str(step)})

        return {
            "control_title": desc_data.get("control_title", "Enhanced Control Description"),
            "control_description_steps": formatted_steps,
            "control_rationale": desc_data.get("control_rationale", ""),
        }

    def _parse_enhanced_control_metadata(self, meta_resp: str) -> Dict:
        """Parse enhanced control metadata response with additional metrics"""
        try:
            metadata_list = self.safe_loads_json(meta_resp, "EnhancedControlMetadata")
            if metadata_list:
                metadata = metadata_list[0]
                # Normalize keys to lowercase
                normalized_metadata = {k.lower().replace(' ', '_'): v for k, v in metadata.items()}

                return {
                    "control_nature": normalized_metadata.get("control_nature", "Manual"),
                    "control_type": normalized_metadata.get("control_type", "Preventive"),
                    "frequency": normalized_metadata.get("frequency", "Monthly"),
                    "financial_statement_assertions": normalized_metadata.get("financial_statement_assertions", []),
                    "automation_level": normalized_metadata.get("automation_level", 0),
                    "key_performance_indicators": normalized_metadata.get("key_performance_indicators", []),
                    "control_effectiveness_measures": normalized_metadata.get("control_effectiveness_measures", [])
                }
            else:
                return self._get_default_enhanced_metadata()
        except Exception as e:
            logger.error(f"Error parsing enhanced control metadata: {e}")
            return self._get_default_enhanced_metadata()

    def _get_default_enhanced_metadata(self) -> Dict:
        """Get default enhanced metadata when parsing fails"""
        return {
            "control_nature": "Manual",
            "control_type": "Preventive",
            "frequency": "Monthly",
            "financial_statement_assertions": ["Accuracy", "Completeness"],
            "automation_level": 0,
            "key_performance_indicators": [],
            "control_effectiveness_measures": []
        }

    def _merge_enhanced_control_with_metadata(self, control: Dict, metadata: Dict) -> Dict:
        """Merge enhanced control description with extracted metadata"""
        return {
            "control_no": 1,
            "control_title": control.get("control_title", ""),
            "control_nature": metadata.get("control_nature", "Manual"),
            "control_type": metadata.get("control_type", "Preventive"),
            "frequency": metadata.get("frequency", "Monthly"),
            "control_description_steps": control.get("control_description_steps", []),
            "control_rationale": control.get("control_rationale", ""),
            "financial_statement_assertions": metadata.get("financial_statement_assertions", []),
            "automation_level": metadata.get("automation_level", 0),
            "key_performance_indicators": metadata.get("key_performance_indicators", []),
            "control_effectiveness_measures": metadata.get("control_effectiveness_measures", [])
        }

    def _get_default_control_description(self) -> Dict:
        """Get default control description when generation fails"""
        return {
            "control_title": "Control Description Steps",
            "control_description_steps": [{"step": "Review and validate control implementation"}],
            "control_nature": "Manual",
            "control_type": "Preventive",
            "frequency": "Monthly",
            "financial_statement_assertions": ["Accuracy", "Completeness"]
        }

    def _format_control_description_for_metadata(self, control: Dict) -> str:
        """Format control description for metadata extraction"""
        title = control.get("control_title", "")
        steps = control.get("control_description_steps", [])

        step_texts = []
        for step in steps:
            if isinstance(step, dict):
                step_texts.append(step.get("step", ""))
            else:
                step_texts.append(str(step))

        control_text = f"{title}\n\nSteps:\n" + "\n".join(f"- {step}" for step in step_texts)
        return control_text

    def is_similar(self, a: str, b: str, threshold: float = 0.8) -> bool:
        """Check if two strings are similar using SequenceMatcher"""
        return SequenceMatcher(None, a, b).ratio() > threshold

    def _dedupe_list(self, ctrl_list):
        """Deduplicate control list based on similarity"""
        unique = []
        seen_texts = []
        for ctrl in ctrl_list:
            # flatten all the steps into one string
            txt = " ".join(s["step"] for s in ctrl["control_description_steps"])
            if not any(self.is_similar(txt, prev) for prev in seen_texts):
                unique.append(ctrl)
                seen_texts.append(txt)
        return unique

    
    def generate_inherent_risk_evaluations(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate inherent risk evaluations for all entries using parallel processing."""
        logger.info("📊 Generating inherent risk evaluations for all entries...")
        start_time = time.time()
        
        if not unified_data:
            logger.warning("⚠️ No data to process")
            return []
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
       
            for entry in unified_data:
                future = executor.submit(
                    self.prompt_executor.generate_single_inherent_risk_evaluation,
                    entry
                )
                future_to_entry[future] = entry
            
            for future in as_completed(future_to_entry):
                entry = future_to_entry[future]
                try:
                    enhanced_entry = future.result()
                    enhanced_data.append(enhanced_entry)
                except Exception as exc:
                    logging.error(f'Inherent risk evaluation failed for entry {entry}: {exc}')
                    enhanced_data.append(entry)
        
        elapsed_time = time.time() - start_time
        logger.info(f"✅ Generated inherent risk evaluations for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data
    
    def evaluate_control_assessment(self, unified_data: List[Dict]) -> List[Dict]:
        """
        Evaluate control assessment for each entry using control_assessment_evaluation_prompt.
        """
        print("🎯 Evaluating control assessment for all entries...")
        start_time = time.time()
        
        if not unified_data:
            print("⚠️ No data to process")
            return []
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
            for entry in unified_data:
                future = executor.submit(
                    self.prompt_executor.evaluate_single_control_assessment,
                    entry
                )
                future_to_entry[future] = entry
            
            for future in as_completed(future_to_entry):
                entry = future_to_entry[future]
                try:
                    enhanced_entry = future.result()
                    enhanced_data.append(enhanced_entry)
                except Exception as exc:
                    logging.error(f'Control assessment evaluation failed for entry {entry}: {exc}')
                    enhanced_data.append(entry)
        
        elapsed_time = time.time() - start_time
        logger.info(f"✅ Evaluated control assessment for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data
    
    def generate_sample_sizes(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate sample sizes for all entries using parallel processing."""
        logger.info("📊 Generating sample sizes for all entries...")
        start_time = time.time()
        
        if not unified_data:
            logger.warning("⚠️ No data to process")
            return []
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
            for entry in unified_data:
                future = executor.submit(
                    self.prompt_executor.generate_single_sample_size,
                    entry
                )
                future_to_entry[future] = entry
            
            for future in as_completed(future_to_entry):
                entry = future_to_entry[future]
                try:
                    enhanced_entry = future.result()
                    enhanced_data.append(enhanced_entry)
                except Exception as exc:
                    logging.error(f'Sample size generation failed for entry {entry}: {exc}')
                    enhanced_data.append(entry)
        
        elapsed_time = time.time() - start_time
        logger.info(f"✅ Generated sample sizes for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data
    
    def evaluate_tod(self, unified_data: List[Dict]) -> List[Dict]:
        """Evaluate Test of Design (TOD) for all entries using parallel processing."""
        logger.info("🎯 Evaluating Test of Design (TOD) for all entries...")
        start_time = time.time()
        
        if not unified_data:
            logger.warning("⚠️ No data to process")
            return []
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
            for entry in unified_data:
                future = executor.submit(
                    self.prompt_executor.evaluate_single_tod,
                    entry
                )
                future_to_entry[future] = entry
            
            for future in as_completed(future_to_entry):
                entry = future_to_entry[future]
                try:
                    enhanced_entry = future.result()
                    enhanced_data.append(enhanced_entry)
                except Exception as exc:
                    logging.error(f'TOD evaluation failed for entry {entry}: {exc}')
                    enhanced_data.append(entry)
        
        elapsed_time = time.time() - start_time
        logger.info(f"✅ Evaluated TOD for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data
    
    def generate_data_analytics(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate data analytics information for all entries using parallel processing."""
        logger.info("📊 Generating data analytics information for all entries...")
        start_time = time.time()
        
        if not unified_data:
            logger.warning("⚠️ No data to process")
            return []
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
            for entry in unified_data:
                future = executor.submit(
                    self.prompt_executor.generate_single_data_analytics,
                    entry
                )
                future_to_entry[future] = entry
            
            for future in as_completed(future_to_entry):
                entry = future_to_entry[future]
                try:
                    enhanced_entry = future.result()
                    enhanced_data.append(enhanced_entry)
                except Exception as exc:
                    logging.error(f'Data analytics generation failed for entry {entry}: {exc}')
                    enhanced_data.append(entry)
        
        elapsed_time = time.time() - start_time
        logger.info(f"✅ Generated data analytics for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data
    
    
    
    def generate_rcm(self, document_type: str = "Regulatory", doc_id: str = None, statedb_manager=None) -> Dict[str, Any]:
        """
        Main method to analyze document from database and generate complete risk control output using page-by-page RAG

        Args:
            document_type: Type of document (default: "Regulatory")
            doc_id: Document ID to retrieve from database
            statedb_manager: StateDB manager instance

        Returns:
            Dictionary containing regulatory RCM data and processing statistics
        """
        start = time.time()

        try:
            logger.info(f"Processing Regulatory RCM generation for document: {self.metadata.get('id') if self.metadata else 'Unknown'}")
            logger.info(("📄 Document type in regulatory:", document_type))

            # 1) Extract processes page-by-page from database
            logger.info("🔍 Extracting processes page-by-page from database...")
            processes = self.extract_all_processes(doc_id=doc_id, statedb_manager=statedb_manager)

            if not processes:
                logger.warning("⚠️ No processes found.")
                result = {
                    "processes": [],
                    "document_type": document_type
                }
                return result
            else:
                logger.info(f"✅ Successfully extracted {len(processes)} unique processes from database")

            # 2) Extract risks from processes
            logger.info("⚠️ Step 2: Extracting risks from processes...")
            risk_data = self.extract_risks_from_processes(processes)

            if not risk_data:
                logger.warning("⚠️ No risks found.")
                return {
                    "processes": processes,
                    "document_type": document_type
                }

            # 3) Generate controls using RAG approach
            logger.info("🎯 Step 3: Generating controls with RAG...")
            controls_map = self.generate_controls(risk_data, processes)

            # Dedupe controls
            for key in controls_map:
                controls_map[key] = self._dedupe_list(controls_map[key])

            # 4) Merge final output
            logger.info("📦 Step 4: Merging final output...")
            final_data = []

            for risk in risk_data:
                process_name = risk.get("process_name", "")
                subprocess_name = risk.get("subprocess_name", "")
                if isinstance(subprocess_name, list):
                    subprocess_name = tuple(subprocess_name)
                key = (process_name, subprocess_name)

                entry = {
                    "process_name": process_name,
                    "subprocess_name": subprocess_name,
                    "risk_type": risk.get("risk_type", ""),
                    "risk_description": risk.get("risk_description", ""),
                    "controls": controls_map.get(key, []),
                    "source_page": risk.get("original_process", {}).get("source_page", "Unknown")
                }
                final_data.append(entry)
                
            

            # Step 2: Evaluate inherent risk
            logger.info("🎯 Step 2: Evaluating inherent risk...")
            risk_evaluated_data = self.prompt_executor.generate_inherent_risk_evaluations(final_data)

            # Step 3: Generate process descriptions
            logger.info("📝 Step 3: Generating process descriptions...")
            process_desc_data = self.prompt_executor.generate_process_descriptions(risk_evaluated_data)

            # Step 4: Evaluate control assessment
            logger.info("🔎 Step 4: Evaluating control assessment...")
            control_assessed_data = self.prompt_executor.evaluate_control_assessment(process_desc_data)

            # Step 5: Generate enhanced metadata
            logger.info("⚙️ Step 5: Generating enhanced metadata...")
            enhanced_unified_data = self.prompt_executor.generate_enhanced_metadata(control_assessed_data) 

            # Step 6: Generate checklists
            logger.info("📋 Step 6: Generating checklists...")
            self.prompt_executor.generate_checklists(enhanced_unified_data)

            # Step 7: Generate sample sizes
            logger.info("📊 Step 7: Generating sample sizes...")
            sample_sized_data = self.prompt_executor.generate_sample_sizes(enhanced_unified_data)

            # Step 8: Evaluate Test of Design
            logger.info("🎯 Step 8: Evaluating Test of Design (TOD)...")
            final_data = self.prompt_executor.evaluate_tod(sample_sized_data)

            # Step 9: Generate data analytics information
            logger.info("📊 Step 9: Generating data analytics information...")
            final_data_with_da = self.prompt_executor.generate_data_analytics(final_data)
            elapsed_time = time.time() - start

            logger.info(f"✅ Unified analysis completed in {elapsed_time:.2f} seconds.")

            # Prepare final result
            result = {
                "unified_data": final_data_with_da,
                "processes": final_data_with_da,
                "document_type": document_type,
                "analysis_method": "Unified_Extraction_With_Risk_And_Process_Description",
                "total_entries": len(final_data_with_da),
                "processing_stats": {
                    "pages_processed": max([entry.get("source_page", 0) for entry in final_data_with_da]) if final_data_with_da else 0,
                    "average_entries_per_page": len(final_data_with_da) / max([entry.get("source_page", 1) for entry in final_data_with_da]) if final_data_with_da else 0,
                    "processing_time_seconds": elapsed_time
                }
            }
            
            rcm = {"risk_control_matrix": result}
            
            logger.info("🎉 Unified analysis complete! Outputs saved to 'output'")
            logger.info(f"📊 Summary: {len(final_data_with_da)} unified entries with complete analysis")
            logger.info(f"📄 Processing: {result['processing_stats']['pages_processed']} pages")

            return rcm

        except Exception as e:            
            logger.error(f"Error processing regulatory document: {e}")
            return {
                "processes": [],
                "document_type": document_type
            }
            
    def validate_with_schema(self, raw_response: str, schema_model, label: str):
        """Validate LLM response against the provided Pydantic schema."""
        try:
            validated = schema_model.model_validate_json(raw_response)
            return validated.model_dump()
        except Exception as e:
            logging.error(f"{label}: Schema validation failed: {e}")
            return None

    def generate_and_validate_with_retries(self, prompt: str, schema_model, label: str,
                                          response_format: str = 'json',
                                          feature: str = "CHECKLIST_CREATION",
                                          max_retries: int = 2):
        """
        Generate LLM response and validate with retries.

        Args:
            prompt: The prompt to send to the LLM
            schema_model: Pydantic schema model for validation
            label: Label for logging purposes
            response_format: Response format (default: 'json')
            feature: Feature name for generation (default: "CHECKLIST_CREATION")
            max_retries: Maximum number of retry attempts (default: 2, total 3 attempts)

        Returns:
            Validated response as dict, or None if all retries fail
        """
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                # Generate response
                if attempt == 0:
                    print(f"📤 Generating {label} (attempt {attempt + 1}/{max_retries + 1})...", flush=True)
                else:
                    print(f"🔄 Retrying {label} (attempt {attempt + 1}/{max_retries + 1})...", flush=True)
                    # Add retry hint to prompt
                    retry_prompt = f"{prompt}\n\n**IMPORTANT**: Previous attempt failed validation with error: {last_error}. Please ensure the response strictly follows the provided JSON schema."
                    prompt = retry_prompt

                response = self.generator.generate_response(prompt, response_format=response_format, feature=feature)

                # Pre-process response to handle common LLM mistakes
                response_cleaned = self._preprocess_response_for_validation(response, schema_model.__name__)

                # Validate response
                validated = schema_model.model_validate_json(response_cleaned)
                print(f"✅ {label} validated successfully on attempt {attempt + 1}", flush=True)
                return validated.model_dump()

            except Exception as e:
                last_error = str(e)
                logger.error(f"{label}: Validation failed on attempt {attempt + 1}/{max_retries + 1}: {e}")
                print(f"⚠️ {label} validation failed on attempt {attempt + 1}: {e}", flush=True)

                if attempt == max_retries:
                    logger.error(f"{label}: All retry attempts exhausted. Returning None.")
                    print(f"❌ {label}: All {max_retries + 1} attempts failed", flush=True)
                    return None

        return None

    def _preprocess_response_for_validation(self, response: str, schema_name: str) -> str:
        """Pre-process LLM response to handle common formatting mistakes."""
        try:
            import json
            data = json.loads(response)

            # Determine if schema is likely a RootModel (expects array) or BaseModel (expects object)
            # RootModel schemas typically have these names
            root_model_indicators = [
                'InherentRiskEvaluationResponse',
                'ControlAssessmentResponse',
                'UnifiedExtractionResponse',
                'RegulationsExtractionResponse',
                'RegulatoryProcessExtractionResponse',
                'RiskExtractionResponse',
                'EnhancedMetadataResponse',
                'ControlMetadataEnhancedResponse'
            ]
            is_likely_root_model = any(indicator in schema_name for indicator in root_model_indicators)

            # Case 1: Wrapped in object with single key
            if isinstance(data, dict) and len(data) == 1:
                key = list(data.keys())[0]
                value = data[key]
                # If value is a list, only unwrap for RootModel schemas
                if isinstance(value, list):
                    if is_likely_root_model:
                        return json.dumps(value)  # Unwrap for RootModel
                    else:
                        # For BaseModel, keep the wrapper object (e.g., {"checklist": [...]})
                        return json.dumps(data)
                elif isinstance(value, dict):
                    if is_likely_root_model:
                        return json.dumps([value])  # Wrap for RootModel
                    else:
                        return json.dumps(value)  # Don't wrap for BaseModel

            # Case 2: Single object but schema expects array (RootModel)
            if isinstance(data, dict) and is_likely_root_model:
                schema_keywords = {'type', 'description', 'properties', 'items', 'required', '$schema'}
                data_keys = set(data.keys())
                if len(data_keys - schema_keywords) > len(data_keys & schema_keywords):
                    return json.dumps([data])

            # Case 3: Schema definition returned
            if isinstance(data, dict) and 'type' in data and 'description' in data:
                logger.warning(f"LLM returned schema definition. Returning empty array.")
                if is_likely_root_model:
                    return json.dumps([])
                else:
                    return json.dumps({})

            return response
        except Exception as e:
            logger.warning(f"Error in preprocessing: {e}")
            return response