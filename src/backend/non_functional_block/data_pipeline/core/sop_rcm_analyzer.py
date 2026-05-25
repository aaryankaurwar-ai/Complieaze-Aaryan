import json
import logging
import time
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from click import prompt
from src.backend.non_functional_block.data_pipeline.core.rcm_common_prompt_runner import CommonPromptExecutor
from src.backend.non_functional_block.data_pipeline.core.rcm_utils import JsonResponseParser
from src.backend.non_functional_block.data_pipeline.core.rcm_early_consolidator import RCMEarlyStageConsolidator
from src.backend.non_functional_block.data_pipeline.core.json_schemas import UnifiedExtractionResponse

class SopRcmAnalyzer:

    def __init__(self, generator, content, config, prompts, statedb_manager=None, metadata=None):
        self.generator = generator
        self.content = content
        self.config = config
        self.unified_prompts = prompts
        self.statedb_manager = statedb_manager
        self.metadata = metadata
        self.max_workers = config.get('RCM_CONFIGURATION', {}).get('MAX_WORKERS', 10)
        self.prompt_executor = CommonPromptExecutor(self.generator, self.unified_prompts,self.config)

    # ==================== JSON Extraction & Parsing ====================

    def extract_json_from_response(self, text: str) -> str:
        """Extract JSON content from AI response - delegates to shared utility"""
        return JsonResponseParser.extract_json_from_response(text)

    def safe_loads_json(self, raw: str, label: str) -> List[Dict]:
        """Parse JSON response as array - delegates to shared utility"""
        return JsonResponseParser.safe_parse_json_array(raw, label)

    def _ensure_json_instruction(self, prompt: str, response_format: str) -> str:
        """
        Ensure prompts used with JSON response mode explicitly mention JSON.
        Some providers (via OpenRouter) reject `json_object` mode otherwise.
        """
        if response_format == 'json' and 'json' not in prompt.lower():
            return (
                f"{prompt}\n\n"
                "CRITICAL FORMATTING RULES:\n"
                "1. Return only valid JSON that strictly follows the provided schema\n"
                "2. For array schemas, return the array directly - do NOT wrap in objects with keys like 'items', 'root', or 'data'\n"
                "3. For Literal fields, return ONLY one exact value from the allowed options - do NOT use slashes (/) or pipes (|) to combine values\n"
                "4. If no data is found, return an empty JSON array [] NOT an empty object {}\n"
                "5. Example: If schema requires Literal['A', 'B', 'C'], return 'A' NOT 'A/B' or 'A|B'"
            )
        return prompt


    def _is_schema_definition_payload(self, payload: Any) -> bool:
        """Detect schema-definition payloads returned instead of actual data."""
        if not isinstance(payload, dict):
            return False
        if '$defs' in payload or '$schema' in payload:
            return True
        payload_type = payload.get('type')
        if payload_type in ('array', 'object') and ('properties' in payload or 'items' in payload):
            return True
        return False

    def _normalize_unified_entries(self, raw_data: Any, label: str) -> List[Dict]:
        """
        Normalize unified extraction output into a flat list of valid dict entries.
        Handles nested lists, root-wrapped objects, and schema echoes.
        """
        required_keys = {'process_name', 'subprocess_name', 'risk_description', 'risk_type', 'control_description'}
        allowed_risk_types = {'Financial', 'Operational', 'Regulatory', 'Reputational'}

        def _flatten(items: Any) -> List[Any]:
            if isinstance(items, list):
                flat = []
                for item in items:
                    flat.extend(_flatten(item))
                return flat
            return [items]

        # Unwrap root-wrapped response shape if present
        if isinstance(raw_data, dict) and isinstance(raw_data.get('root'), list):
            raw_data = raw_data.get('root')

        candidates = _flatten(raw_data)
        normalized: List[Dict] = []

        for item in candidates:
            if not isinstance(item, dict):
                continue
            if self._is_schema_definition_payload(item):
                logging.warning(f"{label}: Skipping schema-definition payload item")
                continue
            if not required_keys.issubset(item.keys()):
                continue

            risk_type = str(item.get('risk_type', '')).strip()
            if risk_type not in allowed_risk_types:
                continue

            cleaned_item = {
                'process_name': str(item.get('process_name', '')).strip(),
                'subprocess_name': str(item.get('subprocess_name', '')).strip(),
                'risk_description': str(item.get('risk_description', '')).strip(),
                'risk_type': risk_type,
                'control_description': str(item.get('control_description', '')).strip(),
            }

            # Keep only materially usable entries
            if cleaned_item['process_name'] and cleaned_item['risk_description'] and cleaned_item['control_description']:
                normalized.append(cleaned_item)

        return normalized

    def validate_with_schema(self, response: str, schema_model, label: str):
        """
        Validate LLM response against the provided Pydantic schema.

        Args:
            response: Raw JSON string response from LLM
            schema_model: Pydantic model class to validate against
            label: Label for logging purposes

        Returns:
            Validated data as dict/list, or None if validation fails
        """
        try:
            json_str = self.extract_json_from_response(response)
            if not json_str:
                logging.warning(f"{label}: No JSON found in response")
                return None

            # Normalize LLM output to match schema expectations
            try:
                parsed = json.loads(json_str)

                # Detect if LLM echoed back the schema definition instead of data
                if isinstance(parsed, dict) and self._is_schema_definition_payload(parsed):
                    logging.warning(f"{label}: LLM returned schema definition instead of data, skipping")
                    return None

                is_root_model = getattr(schema_model, '__pydantic_root_model__', False)
                
                # NEW: Handle common wrapper keys (items, root, data, results, entries)
                if isinstance(parsed, dict) and is_root_model:
                    common_wrapper_keys = ['items', 'root', 'data', 'results', 'entries']
                    for key in common_wrapper_keys:
                        if key in parsed and isinstance(parsed[key], list):
                            logging.debug(f"{label}: Unwrapping '{key}' wrapper for RootModel")
                            json_str = json.dumps(parsed[key])
                            parsed = parsed[key]
                            break
                
                if isinstance(parsed, dict) and is_root_model:
                    # RootModel[List[...]] with empty object should be treated as empty list
                    if not parsed:
                        logging.info(f"{label}: Empty object returned for RootModel; normalizing to empty list")
                        json_str = "[]"
                        parsed = []

                    # RootModel expects list, LLM returned single dict -> wrap
                    if isinstance(parsed, dict):
                        json_str = json.dumps([parsed])
                elif isinstance(parsed, list) and is_root_model:
                    # Flatten nested lists for RootModel responses and remove schema echo items
                    flattened = []
                    for item in parsed:
                        if isinstance(item, list):
                            flattened.extend(item)
                        else:
                            flattened.append(item)
                    # Handle malformed placeholder entries such as [{}]
                    if flattened and all(isinstance(item, dict) and not item for item in flattened):
                        logging.info(f"{label}: Empty object list returned for RootModel; normalizing to empty list")
                        flattened = []
                    if any(isinstance(item, dict) and self._is_schema_definition_payload(item) for item in flattened):
                        logging.warning(f"{label}: LLM returned schema definition inside list, skipping")
                        return None
                    json_str = json.dumps(flattened)
                elif isinstance(parsed, list) and not is_root_model and len(parsed) == 1 and isinstance(parsed[0], dict):
                    # BaseModel expects object, LLM returned single-element list -> unwrap
                    json_str = json.dumps(parsed[0])
            except (json.JSONDecodeError, TypeError):
                pass

            validated = schema_model.model_validate_json(json_str)
            logging.debug(f"{label}: Schema validation successful")
            return validated.model_dump()
        except Exception as e:
            logging.error(f"{label}: Schema validation failed: {e}")
            return None

    # ==================== Data Extraction ====================

    def _extract_unified_data_from_text(self, text: str, page_number: int = None) -> List[Dict]:
        """Extract processes, risks, and controls from a single page's text using unified prompt."""
        if not text.strip():
            return []

        # Reduced logging for performance
        try:
            text_preview = " ".join(text.split())[:500]
            logging.info(
                f"UnifiedExtraction_Page_{page_number or 'Unknown'}: "
                f"input_text_chars={len(text)}, preview={text_preview!r}"
            )

            schema_json = json.dumps(UnifiedExtractionResponse.model_json_schema(), indent=2)
            unified_req = self.unified_prompts['textdb']['unified_extraction_prompt'].format_prompt(
                page_content=text,
                schema=schema_json
            ).to_string()

            if page_number:
                unified_req += f"\n\n**Note: This content is from page {page_number} of the document.**"

            unified_req = self._ensure_json_instruction(unified_req, response_format='json')
            # UnifiedExtractionResponse is a RootModel[List[...]] and needs a top-level JSON array.
            # Use json_array mode so provider does not force {"type":"json_object"} output.
            unified_resp = self.generator.generate_response(
                unified_req,
                response_format='json_array',
                feature="CHECKLIST_CREATION"
            )
            
            print("unified_resp...........",unified_resp,flush=True)
            # Validate response against schema
            validated_data = self.validate_with_schema(unified_resp, UnifiedExtractionResponse, f"UnifiedExtraction_Page_{page_number or 'Unknown'}")
            if validated_data is not None:
                unified_data_raw = validated_data if isinstance(validated_data, list) else validated_data.get('root', [])
            else:
                # Fallback to safe_loads_json if schema validation fails
                unified_data_raw = self.safe_loads_json(unified_resp, f"Unified_Data_Page_{page_number or 'Unknown'}")

                # Handle case where LLM returns empty dict instead of empty list
                if isinstance(unified_data_raw, dict) and not unified_data_raw:
                    logging.info(f"UnifiedExtraction_Page_{page_number or 'Unknown'}: Empty dict returned, converting to empty list")
                    unified_data_raw = []

            unified_data = self._normalize_unified_entries(unified_data_raw, f"Unified_Data_Page_{page_number or 'Unknown'}")
            
            if unified_data:
                enhanced_data = []
                for entry in unified_data:
                    enhanced_entry = {
                        'process_name': entry.get('process_name', ''),
                        'subprocess_name': entry.get('subprocess_name', ''),
                        'risk_description': entry.get('risk_description', ''),
                        'risk_type': entry.get('risk_type', ''),
                        'control_description': entry.get('control_description', ''),
                        'page_content': text,
                        'page_number': page_number,
                        'original_data': entry
                    }
                    enhanced_data.append(enhanced_entry)
                
                return enhanced_data
            else:
                return []
                
        except Exception as e:
            logging.error(f"Error extracting unified data from page {page_number}: {e}")
            return []
    
    def get_page_text_by_page(self, doc_id=None, statedb_manager=None):
        """
        Retrieve page-by-page text from the database.

        Args:
            doc_id: Document ID (optional, uses self.metadata['id'] if not provided)
            statedb_manager: StateDB manager instance (optional, uses self.statedb_manager if not provided)

        Returns:
            List[Dict]: List of dictionaries with 'text' and 'page_number' keys

        Example:
            [
                {'text': 'page 1 content...', 'page_number': 1},
                {'text': 'page 2 content...', 'page_number': 2},
                ...
            ]
        """
        # Use provided parameters or fall back to instance variables
        if statedb_manager is None:
            statedb_manager = self.statedb_manager

        if doc_id is None and self.metadata:
            doc_id = self.metadata.get('id')

        if not statedb_manager:
            logging.error("statedb_manager is required but not provided")
            return []

        if not doc_id:
            logging.error("doc_id is required but not provided")
            return []

        try:
            # Get page count from docmeta table
            # Query: select count(*) from docmeta where id like 'doc_id-%' and meta->>'doc_type'='page'
            page_count_result = statedb_manager.text_db.execute_query(
                f"""SELECT count(*) FROM docmeta WHERE id LIKE '{doc_id}-%' AND meta->>'doc_type'='page';"""
            )
            page_count = page_count_result[0]['count']

            logging.info(f"Retrieved page count: {page_count} for document ID: {doc_id}")

            # Retrieve text for all pages in a single batch query (OPTIMIZED)
            page_ids = [f"'{doc_id}-{i}'" for i in range(page_count)]
            batch_query = f"SELECT id, text FROM doctext WHERE id IN ({','.join(page_ids)});"

            text_results = statedb_manager.text_db.execute_query(batch_query)

            # Create a dictionary for O(1) lookup
            text_dict = {result['id']: result['text'] for result in text_results}

            # Build page data list maintaining order
            page_data_list = []
            for i in range(page_count):
                page_id = f"{doc_id}-{i}"
                if page_id in text_dict:
                    page_data_list.append({
                        'text': text_dict[page_id],
                        'page_number': i + 1  # 1-indexed for user-facing page numbers
                    })
                    logging.debug(f"Retrieved text for page {i + 1} (ID: {page_id})")
                else:
                    logging.warning(f"No text found for page {i + 1} (ID: {page_id})")

            logging.info(f"Successfully retrieved {len(page_data_list)} pages for document ID: {doc_id}")
            return page_data_list

        except Exception as e:
            logging.error(f"Error retrieving page text for document ID {doc_id}: {e}")
            import traceback
            logging.error(traceback.format_exc())
            return []
    
    def generate_inherent_risk_evaluations(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate inherent risk evaluations for all entries using parallel processing."""
        start_time = time.time()

        if not unified_data:
            logging.warning("⚠️ No data to process")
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
        logging.info(f"✅ Generated inherent risk evaluations for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data

    def evaluate_control_assessment(self, unified_data: List[Dict]) -> List[Dict]:
        """
        Evaluate control assessment for each entry using control_assessment_evaluation_prompt.
        """
        logging.info("🎯 Evaluating control assessment for all entries...")
        start_time = time.time()

        if not unified_data:
            logging.warning("⚠️ No data to process")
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
        logging.info(f"✅ Evaluated control assessment for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data

    
    def generate_sample_sizes(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate sample sizes for all entries using parallel processing."""
        logging.info("📊 Generating sample sizes for all entries...")
        start_time = time.time()

        if not unified_data:
            logging.warning("⚠️ No data to process")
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
        logging.info(f"✅ Generated sample sizes for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data


    def evaluate_tod(self, unified_data: List[Dict]) -> List[Dict]:
        """Evaluate Test of Design (TOD) for all entries using parallel processing."""
        logging.info("🎯 Evaluating Test of Design (TOD) for all entries...")
        start_time = time.time()

        if not unified_data:
            logging.warning("⚠️ No data to process")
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
        logging.info(f"✅ Evaluated TOD for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data
    
    def generate_data_analytics(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate data analytics information for all entries using parallel processing."""
        logging.info("📊 Generating data analytics information for all entries...")
        start_time = time.time()
        
        if not unified_data:
            logging.warning("⚠️ No data to process")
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
        logging.info(f"✅ Generated data analytics for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data
    
    
    def generate_rcm(self, pdf_path: str = None, document_type: str = "SOP", doc_id: str = None, statedb_manager=None) -> Dict[str, Any]:
        """
        Main method to analyze PDF and generate complete risk control output.

        Args:
            pdf_path: Path to PDF (legacy parameter, can be None)
            document_type: Type of document being processed (default: "SOP")
            doc_id: Document ID to retrieve from database (optional, uses self.metadata['id'] if not provided)
            statedb_manager: StateDB manager instance (optional, uses self.statedb_manager if not provided)

        Returns:
            Dictionary containing unified RCM data and processing statistics
        """
        start = time.time()

        try:
            logging.info(f"📄 Document type in rcm: {document_type}")

            # Get page text from database
            page_data_list = self.get_page_text_by_page(doc_id=doc_id, statedb_manager=statedb_manager)

            if not page_data_list:
                logging.warning("⚠️ No pages found in database.")
                return {"unified_data": [], "document_type": document_type}

            logging.info(f"📚 Retrieved {len(page_data_list)} pages from database")

            # Step 1: Extract unified data from all pages (PARALLEL PROCESSING)
            logging.info("🔍 Step 1: Extracting unified data from PDF pages (parallel)...")
            unified_data = []

            # Process pages in parallel for faster extraction
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_page = {
                    executor.submit(self._extract_unified_data_from_text, page_data['text'], page_data['page_number']): page_data
                    for page_data in page_data_list
                }

                for future in as_completed(future_to_page):
                    page_data = future_to_page[future]
                    try:
                        page_unified_data = future.result()
                        logging.info(f"   - Extracted {len(page_unified_data)} entries from page {page_data['page_number']}")
                        unified_data.extend(page_unified_data)
                    except Exception as exc:
                        logging.error(f'Page {page_data["page_number"]} extraction failed: {exc}')
                

            # Deduplicate entries based on unique risk_description only
            # This ensures the same risk is not duplicated across processes/subprocesses
            seen_risks = set()
            deduplicated_data = []
            original_count = len(unified_data)

            for entry in unified_data:
                risk_desc = entry.get('risk_description', '').lower().strip()
                process_name = entry.get('process_name', '').lower().strip()

                # Only add if risk_description is unique and process_name exists
                if risk_desc and process_name and risk_desc not in seen_risks:
                    deduplicated_data.append(entry)
                    seen_risks.add(risk_desc)

            unified_data = deduplicated_data
            duplicates_removed = original_count - len(unified_data)
            logging.info(f"🔄 Deduplication: Removed {duplicates_removed} duplicate risks, {len(unified_data)} unique risks remaining")

            if not unified_data:
                logging.warning("⚠️ No unified data found after extraction.")
                return {"unified_data": [], "document_type": document_type}

            logging.info(f"✅ Successfully extracted {len(unified_data)} unified entries from PDF")

            # Step 2: Evaluate inherent risk
            logging.info("🎯 Step 2: Moving this step after 3.5...")
            #risk_evaluated_data = self.prompt_executor.generate_inherent_risk_evaluations(unified_data)

            # Step 3: Generate process descriptions
            logging.info("📝 Step 3: Generating process descriptions...")
            process_desc_data = self.prompt_executor.generate_process_descriptions(unified_data)
            

            # Step 3.5: Early-stage semantic consolidation based on process_description (90% threshold)
            logging.info("🔄 Step 3.5: Performing early-stage semantic consolidation based on process descriptions...")
            # early_consolidation_mapping = None
            # process_desc_data_before_consolidation = None  # Store original data for verification

            # Use parameter if provided, otherwise fall back to instance variable
            effective_statedb_manager = statedb_manager if statedb_manager else self.statedb_manager

            try:
                early_consolidator = RCMEarlyStageConsolidator(
                    embedding_model=effective_statedb_manager.embedding_model if effective_statedb_manager and hasattr(effective_statedb_manager, 'embedding_model') else None,
                    generator=self.generator,
                    config=self.config
                )

                # Only consolidate if we have both embedding model and generator
                if early_consolidator.embedding_model and early_consolidator.generator:
                    processes_before_early_consolidation = len(process_desc_data)

                    # IMPORTANT: Store original data before consolidation for verification
                    # process_desc_data_before_consolidation = [p.copy() for p in process_desc_data]

                    # Get both consolidated processes and mapping for verification
                    process_desc_data_consolidated, early_consolidation_mapping = early_consolidator.consolidate_processes(
                        process_desc_data,
                        return_mapping=True
                    )
                    processes_after_early_consolidation = len(process_desc_data_consolidated)

                    duplicates_merged = processes_before_early_consolidation - processes_after_early_consolidation
                    logging.info(f"✅ Early consolidation: {processes_before_early_consolidation} → {processes_after_early_consolidation} processes ({duplicates_merged} duplicates merged)")

                    # Use consolidated data for remaining steps
                    process_desc_data = process_desc_data_consolidated

                else:
                    logging.warning("⚠️ Embedding model or LLM generator not available, skipping early-stage consolidation")

            except Exception as e:
                logging.error(f"❌ Error during early-stage consolidation: {e}")
                logging.exception(e)
            
            # moving step 2 here after early consolidation
            # Step 2: Evaluate inherent risk
            logging.info("🎯 Step 2: Evaluating inherent risk...")
            risk_evaluated_data = self.prompt_executor.generate_inherent_risk_evaluations(process_desc_data)

            # Step 4: Evaluate control assessment
            logging.info("🔎 Step 4: Evaluating control assessment...")
            control_assessed_data = self.prompt_executor.evaluate_control_assessment(risk_evaluated_data)

            # Step 5: Generate enhanced metadata
            logging.info("⚙️ Step 5: Generating enhanced metadata...")
            enhanced_unified_data = self.prompt_executor.generate_enhanced_metadata(control_assessed_data)

            # Step 6: Generate checklists
            logging.info("📋 Step 6: Generating checklists...")
            self.prompt_executor.generate_checklists(enhanced_unified_data)

            # Step 7: Generate sample sizes
            logging.info("📊 Step 7: Generating sample sizes...")
            sample_sized_data = self.prompt_executor.generate_sample_sizes(enhanced_unified_data)

            # Step 8: Evaluate Test of Design
            logging.info("🎯 Step 8: Evaluating Test of Design (TOD)...")
            final_data = self.prompt_executor.evaluate_tod(sample_sized_data)

            # Step 9: Generate data analytics information
            logging.info("📊 Step 9: Generating data analytics information...")
            final_data_with_da = self.prompt_executor.generate_data_analytics(final_data)

            elapsed_time = time.time() - start
            logging.info(f"✅ Unified analysis completed in {elapsed_time:.2f} seconds.")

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

            logging.info("🎉 Unified analysis complete! Outputs saved to 'output'")
            logging.info(f"📊 Summary: {len(final_data_with_da)} unified entries with complete analysis")
            logging.info(f"📄 Processing: {result['processing_stats']['pages_processed']} pages")

            return rcm

        except Exception as e:
            logging.error(f"❌ Error processing file: {e}")
            return {"unified_data": []}
    
    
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
                logging.warning(f"LLM returned schema definition. Returning empty array.")
                if is_likely_root_model:
                    return json.dumps([])
                else:
                    return json.dumps({})

            return response
        except Exception as e:
            logging.warning(f"Error in preprocessing: {e}")
            return response

        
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

                prompt = self._ensure_json_instruction(prompt, response_format=response_format)
                response = self.generator.generate_response(prompt, response_format=response_format, feature=feature)

                # Pre-process response to handle common LLM mistakes
                response_cleaned = self._preprocess_response_for_validation(response, schema_model.__name__)

                # Validate response
                validated = schema_model.model_validate_json(response_cleaned)
                print(f"✅ {label} validated successfully on attempt {attempt + 1}", flush=True)
                return validated.model_dump()

            except Exception as e:
                last_error = str(e)
                logging.error(f"{label}: Validation failed on attempt {attempt + 1}/{max_retries + 1}: {e}")
                print(f"⚠️ {label} validation failed on attempt {attempt + 1}: {e}", flush=True)

                if attempt == max_retries:
                    logging.error(f"{label}: All retry attempts exhausted. Returning None.")
                    print(f"❌ {label}: All {max_retries + 1} attempts failed", flush=True)
                    return None

        return None
