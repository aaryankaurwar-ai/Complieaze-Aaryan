# rcm_common_prompt_runner.py

from ast import Dict
from typing import List,List, Dict, Any
import logging
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import re
from json import JSONDecodeError
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.data_pipeline.core.json_schemas import (
    InherentRiskEvaluationResponse,
    ControlAssessmentResponse,
    SampleSizeResponse,
    TODResponse,
    DataAnalyticsResponse,
    ProcessDescription,
    ControlMetadataEnhancedResponse,
    AuditChecklistResponse,
    ChecklistStepsResponse
)

def _schema_json(model) -> str:
    """Return JSON schema string for a Pydantic model."""
    return json.dumps(model.model_json_schema(), indent=2)

from src.backend.non_functional_block.data_pipeline.core.rcm_utils import JsonResponseParser


logger = logger.bind(phase="rcm_generation")

class CommonPromptExecutor:
    
    def __init__(self, generator, unified_prompts, config):
        self.generator = generator
        self.unified_prompts = unified_prompts
        self.config = config
        self.max_workers = self.config.get('MAX_WORKERS', 10) if isinstance(self.config, dict) else 10

    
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

    def _calculate_inherent_risk_rating(self, score):
        """
        Calculate inherent risk rating based on score using client-defined bands.
        This ensures consistent and accurate ratings regardless of LLM interpretation.

        Scale:
        - 1–3: Low Risk
        - 4–6: Medium Risk
        - 7–10: High Risk
        - 11–15: Very High Risk
        - 16–25: Significant Risk
        """
        try:
            score_int = int(float(score)) if score else 0

            if score_int <= 3:
                return "Low Risk"
            elif score_int <= 6:
                return "Medium Risk"
            elif score_int <= 10:
                return "High Risk"
            elif score_int <= 15:
                return "Very High Risk"
            else:
                return "Significant Risk"
        except (ValueError, TypeError):
            logging.warning(f"Invalid inherent risk score '{score}', defaulting to Medium Risk")
            return "Medium Risk"

    def generate_single_inherent_risk_evaluation(self, entry: Dict) -> Dict:
        """Generate inherent risk evaluation for a single entry."""
        try:
            risk_description = entry.get('risk_description', '')
            sop_text = entry.get('page_content', '')

            if not risk_description or not sop_text:
                return entry

            inherent_risk_req = self.unified_prompts["textdb"]["inherent_risk_evaluation_prompt"].format_prompt(
                risk_description=risk_description,
                sop_text=sop_text,
                schema=_schema_json(InherentRiskEvaluationResponse)
            ).to_string()

            inherent_risk_resp = self._generate_response(inherent_risk_req, response_format='json_array', feature="CHECKLIST_CREATION")

            # Validate response against schema
            validated_data = self.validate_with_schema(inherent_risk_resp, InherentRiskEvaluationResponse, "InherentRiskEvaluation")
            inherent_risk_data = (validated_data if isinstance(validated_data, list) else validated_data.get('root', [])) if validated_data else self.safe_loads_json(inherent_risk_resp, "InherentRiskEvaluation")

            if inherent_risk_data:
                risk_eval = inherent_risk_data[0] if isinstance(inherent_risk_data, list) else inherent_risk_data
                likelihood_score = risk_eval.get("likelihood_of_occurrence_score", "")
                impact_score = risk_eval.get("impact_of_occurrence_score", "")
                inherent_risk_score = risk_eval.get("inherent_risk_score", "")
                llm_risk_rating = risk_eval.get("inherent_risk_rating", "")

                # IMPORTANT: Calculate the rating programmatically to ensure accuracy
                # Don't trust the LLM's rating - calculate it from the score
                if inherent_risk_score:
                    inherent_risk_rating = self._calculate_inherent_risk_rating(inherent_risk_score)

                    # Log if LLM rating differs from calculated rating
                    if llm_risk_rating and llm_risk_rating != inherent_risk_rating:
                        logging.warning(
                            f"LLM risk rating mismatch: Score={inherent_risk_score}, "
                            f"LLM said '{llm_risk_rating}', Corrected to '{inherent_risk_rating}'"
                        )
                else:
                    inherent_risk_rating = llm_risk_rating or ""
            else:
                likelihood_score = ""
                impact_score = ""
                inherent_risk_score = ""
                inherent_risk_rating = ""
            
            # Add inherent risk evaluation fields to entry
            enhanced_entry = {
                **entry,
                "likelihood_of_occurrence_score": likelihood_score,
                "impact_of_occurrence_score": impact_score,
                "inherent_risk_score": inherent_risk_score,
                "inherent_risk_rating": inherent_risk_rating
            }
            
            return enhanced_entry

        except Exception as e:
            logging.error(f"Error generating inherent risk evaluation: {e}")
            return entry
        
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
        if response_format in ('json', 'json_array') and 'json' not in prompt.lower():
            return (
                f"{prompt}\n\n"
                "CRITICAL FORMATTING RULES:\n"
                "1. Return only valid JSON that strictly follows the provided schema\n"
                "2. For array schemas, return the array directly - do NOT wrap in objects with keys like 'items', 'root', or 'data'\n"
                "3. For Literal fields, return ONLY one exact value from the allowed options - do NOT use slashes (/) or pipes (|) to combine values\n"
                "4. Example: If schema requires Literal['A', 'B', 'C'], return 'A' NOT 'A/B' or 'A|B'"
            )
        return prompt

    def _generate_response(self, prompt: str, response_format: str = 'json', feature: str = "CHECKLIST_CREATION"):
        """Centralized generator call with provider compatibility safeguards."""
        prompt = self._ensure_json_instruction(prompt, response_format)
        return self.generator.generate_response(prompt, response_format=response_format, feature=feature)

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

                    # Skip obvious prompt-echo payloads for control assessment responses
                    if label == "ControlAssessment" and isinstance(parsed, dict):
                        normalized_keys = {
                            re.sub(r'[^a-z0-9]+', '_', str(k).strip().lower()).strip('_')
                            for k in parsed.keys()
                        }
                        expected_keys = {
                            "control_weightage",
                            "control_design_score",
                            "control_effectiveness_score",
                            "control_risk_score",
                            "control_risk_percentage",
                            "control_risk_rating",
                            "residual_risk_score",
                            "residual_risk_rating",
                            "control_effective_date",
                            "control_owner",
                        }
                        if normalized_keys and not (normalized_keys & expected_keys):
                            logging.warning(f"{label}: LLM returned non-schema payload (likely prompt echo), skipping")
                            return None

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
                    if flattened and all(isinstance(item, dict) and not item for item in flattened):
                        logging.info(f"{label}: Empty object list returned for RootModel; normalizing to empty list")
                        flattened = []
                    if label == "EnhancedControlMetadata" and flattened and all(isinstance(item, str) for item in flattened):
                        logging.warning(f"{label}: LLM returned string list instead of object list, skipping schema validation")
                        return None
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
        
    def evaluate_single_control_assessment(self, entry: Dict) -> Dict:
        """Evaluate control assessment for a single entry"""
        try:
            risk_description = entry.get('risk_description', '')
            control_description = entry.get('control_description', '')
            inherent_risk_score = entry.get('inherent_risk_score', 9)
            
            # Generate control assessment evaluation prompt
            control_assess_req = self.unified_prompts["textdb"]["control_assessment_evaluation_prompt"].format_prompt(
                risk_description=risk_description,
                control_description=control_description,
                inherent_risk_score=inherent_risk_score,
                schema=_schema_json(ControlAssessmentResponse)
            ).to_string()
            
            control_assess_resp = self._generate_response(control_assess_req, response_format='json_array', feature="CHECKLIST_CREATION")

            # Validate response against schema
            validated_data = self.validate_with_schema(control_assess_resp, ControlAssessmentResponse, "ControlAssessment")
            control_assess_data = (validated_data if isinstance(validated_data, list) else validated_data.get('root', [])) if validated_data else self.safe_loads_json(control_assess_resp, "ControlAssessment")
            
            if control_assess_data:
                assessment = control_assess_data[0] if isinstance(control_assess_data, list) else control_assess_data
                
                # Extract control design score (handle nested structure)
                control_design = assessment.get("control_design_score", {})
                if isinstance(control_design, dict):
                    control_design_score = control_design.get("Score", "")
                else:
                    control_design_score = control_design
                
                # Extract control effectiveness score (handle nested structure)
                control_effectiveness = assessment.get("control_effectiveness_score", {})
                if isinstance(control_effectiveness, dict):
                    control_effectiveness_score = control_effectiveness.get("Score", "")
                else:
                    control_effectiveness_score = control_effectiveness
                
                control_weightage = assessment.get("control_weightage", "")
                control_risk_score = assessment.get("control_risk_score", "")
                control_risk_percentage = assessment.get("control_risk_percentage", "")
                control_risk_rating = assessment.get("control_risk_rating", "")
                residual_risk_score = assessment.get("residual_risk_score", "")
                residual_risk_rating = assessment.get("residual_risk_rating", "")
                control_effective_date = assessment.get("control_effective_date", "")
                control_owner = assessment.get("control_owner", "")
            else:
                control_weightage = ""
                control_design_score = ""
                control_effectiveness_score = ""
                control_risk_score = ""
                control_risk_percentage = ""
                control_risk_rating = ""
                residual_risk_score = ""
                residual_risk_rating = ""
                control_effective_date = ""
                control_owner = ""
            
            # Add control assessment fields to entry
            enhanced_entry = {
                **entry,
                "control_weightage": control_weightage,
                "control_design_score": control_design_score,
                "control_effectiveness_score": control_effectiveness_score,
                "control_risk_score": control_risk_score,
                "control_risk_percentage": control_risk_percentage,
                "control_risk_rating": control_risk_rating,
                "residual_risk_score": residual_risk_score,
                "residual_risk_rating": residual_risk_rating,
                "control_effective_date": control_effective_date,
                "control_owner": control_owner
            }

            return enhanced_entry

        except Exception as e:
            logging.error(f"Error in control assessment evaluation: {e}")
            return entry
        

    def generate_single_sample_size(self, entry: Dict) -> Dict:
        """Generate sample size using direct mapping based on frequency and risk severity."""
        try:
            frequency = entry.get('frequency', 'Monthly')
            inherent_risk_rating = entry.get('inherent_risk_rating', 'Medium Risk')

            # VALIDATION: Normalize and clean input values
            # Strip whitespace and standardize casing
            frequency = str(frequency).strip() if frequency else 'Monthly'
            inherent_risk_rating = str(inherent_risk_rating).strip() if inherent_risk_rating else 'Medium Risk'

            # VALIDATION: Check if frequency is valid
            valid_frequencies = ['Ongoing', 'Daily', 'Weekly', 'Monthly', 'Quarterly', 'Annually']
            if frequency not in valid_frequencies:
                logging.error(f"Invalid frequency '{frequency}'. Valid values: {valid_frequencies}. Defaulting to 'Monthly'")
                frequency = 'Monthly'

            # VALIDATION: Check if risk rating is a frequency value (common error from Excel)
            if inherent_risk_rating in valid_frequencies:
                logging.error(f"CRITICAL: Risk rating '{inherent_risk_rating}' is a frequency value, not a risk severity! "
                             f"This is a data entry error. Defaulting to 'Medium Risk'")
                inherent_risk_rating = 'Medium Risk'

            # Get sample size mapping from config
            sample_size_config = self.config.get('RCM_CONFIGURATION', {}).get('SAMPLE_SIZE_MAPPING', {})

            # Build the mapping table from config, with fallback to hardcoded defaults
            SAMPLE_SIZE_MAPPING = {
                'Ongoing': {
                    'Lower': sample_size_config.get('ONGOING_LOWER', 25),
                    'Medium': sample_size_config.get('ONGOING_MEDIUM', 25),
                    'Higher': sample_size_config.get('ONGOING_HIGHER', 40)
                },
                'Daily': {
                    'Lower': sample_size_config.get('DAILY_LOWER', 15),
                    'Medium': sample_size_config.get('DAILY_MEDIUM', 15),
                    'Higher': sample_size_config.get('DAILY_HIGHER', 25)
                },
                'Weekly': {
                    'Lower': sample_size_config.get('WEEKLY_LOWER', 5),
                    'Medium': sample_size_config.get('WEEKLY_MEDIUM', 5),
                    'Higher': sample_size_config.get('WEEKLY_HIGHER', 8)
                },
                'Monthly': {
                    'Lower': sample_size_config.get('MONTHLY_LOWER', 2),
                    'Medium': sample_size_config.get('MONTHLY_MEDIUM', 2),
                    'Higher': sample_size_config.get('MONTHLY_HIGHER', 3)
                },
                'Quarterly': {
                    'Lower': sample_size_config.get('QUARTERLY_LOWER', 2),
                    'Medium': sample_size_config.get('QUARTERLY_MEDIUM', 2),
                    'Higher': sample_size_config.get('QUARTERLY_HIGHER', 2)
                },
                'Annually': {
                    'Lower': sample_size_config.get('ANNUALLY_LOWER', 1),
                    'Medium': sample_size_config.get('ANNUALLY_MEDIUM', 1),
                    'Higher': sample_size_config.get('ANNUALLY_HIGHER', 1)
                }
            }

            # Map risk rating to risk category
            # Support variations in risk rating strings
            risk_rating_lower = inherent_risk_rating.lower().strip()

            # IMPORTANT: Check in order from most specific to least specific to avoid partial matches
            # Also use exact word boundaries to avoid "low" matching in "below"

            # Higher Risk: "High Risk", "Very High Risk", "Significant Risk", "High", "Very High", "Significant"
            # Check Higher first to avoid "low" being found in "very high" (though that's unlikely)
            if any(pattern in risk_rating_lower for pattern in ['very high risk', 'significant risk', 'very high', 'significant']) or \
               risk_rating_lower in ['high risk', 'high']:
                risk_category = 'Higher'
            # Lower Risk: "Low Risk", "Low"
            elif 'low' in risk_rating_lower:
                risk_category = 'Lower'
            # Medium Risk: "Medium Risk", "Medium"
            elif 'medium' in risk_rating_lower:
                risk_category = 'Medium'
            else:
                # Default to Medium if risk rating is unrecognized
                risk_category = 'Medium'
                logging.warning(f"Unrecognized risk rating '{inherent_risk_rating}', defaulting to Medium")

            # Log the risk classification for debugging
            logging.info(f"Risk classification: '{inherent_risk_rating}' -> category '{risk_category}'")

            # Get sample size from mapping table
            sample_size = SAMPLE_SIZE_MAPPING.get(frequency, {}).get(risk_category, 2)

            # VALIDATION: Check if sample size is within expected range
            if not isinstance(sample_size, (int, float)) or sample_size < 1 or sample_size > 100:
                logging.warning(f"Sample size {sample_size} is out of expected range (1-100). Check configuration.")

            # Log the mapping for debugging with detailed info
            logging.info(f"✓ Sample size determined: Frequency='{frequency}' + Risk='{inherent_risk_rating}' "
                        f"(category='{risk_category}') => Sample Size={sample_size}")
            logging.debug(f"Full mapping: frequency={frequency}, risk_rating={inherent_risk_rating}, "
                         f"risk_category={risk_category}, sample_size={sample_size}")

            # Add sample size to entry
            enhanced_entry = {**entry, "sample_size": sample_size}
            
            return enhanced_entry

        except Exception as e:
            logging.error(f"Error generating sample size: {e}")
            return {**entry, "sample_size": ""}
        
    def evaluate_single_tod(self, entry: Dict) -> Dict:
        """Evaluate Test of Design for a single entry."""
        try:
            # Extract checklist steps as steps_required
            checklist = entry.get('checklist', [])
            steps_required = []
            for item in checklist:
                steps_required.extend(item.get('steps', []))
            
            # If no checklist steps, use control description as fallback
            if not steps_required:
                steps_required = [entry.get('control_description', '')]
            
            risk_description = entry.get('risk_description', '')

            if not steps_required or not risk_description:
                return {**entry, "tod": ""}

            # Format steps_required as string
            steps_text = "\n".join([f"- {step}" for step in steps_required])

            tod_req = self.unified_prompts["textdb"]["tod_prompt"].format_prompt(
                steps_required=steps_text,
                risk_description=risk_description,
                schema=_schema_json(TODResponse)
            ).to_string()

            tod_resp = self._generate_response(tod_req, response_format='json', feature="CHECKLIST_CREATION")

            # Validate response against schema
            validated_data = self.validate_with_schema(tod_resp, TODResponse, "TOD")
            if validated_data:
                tod_result = validated_data.get("tod", "")
            else:
                # Fallback to safe_loads_json if schema validation fails
                tod_data = self.safe_loads_json(tod_resp, "TOD")
                if tod_data:
                    tod_info = tod_data[0] if isinstance(tod_data, list) else tod_data
                    tod_result = tod_info.get("tod", "")
                else:
                    tod_result = ""
            
            # Add TOD result to entry
            enhanced_entry = {**entry, "tod": tod_result}
            
            return enhanced_entry

        except Exception as e:
            logging.error(f"Error evaluating TOD: {e}")
            return {**entry, "tod": ""}
        
    def generate_single_data_analytics(self, entry: Dict) -> Dict:
        """Generate data analytics information for a single entry."""
        try:
            control_description = entry.get('control_description', '')
            
            # Extract checklist steps as steps_required
            checklist = entry.get('checklist', [])
            steps_required = []
            for item in checklist:
                steps_required.extend(item.get('steps', []))
            
            # If no checklist steps, use control description as fallback
            if not steps_required:
                steps_required = [control_description]

            if not control_description:
                return {
                    **entry,
                    "da_performed": "",
                    "da_scenario": "",
                    "additional_da_identification": [],
                    "source_of_da": ""
                }

            # Format steps_required
            steps_text = "\n".join([f"- {step}" for step in steps_required])

            da_req = self.unified_prompts["textdb"]["data_analytics_prompt"].format_prompt(
                control_description=control_description,
                steps_required=steps_text,
                schema=_schema_json(DataAnalyticsResponse)
            ).to_string()

            da_resp = self._generate_response(da_req, response_format='json', feature="CHECKLIST_CREATION")

            # Validate response against schema
            validated_data = self.validate_with_schema(da_resp, DataAnalyticsResponse, "DataAnalytics")
            if validated_data:
                da_performed = validated_data.get("DA_Performed", "")
                da_scenario = validated_data.get("DA_Scenario", "")
                additional_da = validated_data.get("Additional_DA_Identification", [])
                source_of_da = validated_data.get("Source_of_DA", "")
            else:
                # Fallback to safe_loads_json if schema validation fails
                da_data = self.safe_loads_json(da_resp, "DataAnalytics")
                if da_data:
                    da_info = da_data[0] if isinstance(da_data, list) else da_data
                    if not isinstance(da_info, dict):
                        logging.error(f"DA info invalid (type={type(da_info)}): {da_info}")
                        return {
                            **entry,
                            "da_performed": "",
                            "da_scenario": "",
                            "additional_da_identification": [],
                            "source_of_da": ""
                        }
                    da_performed = da_info.get("DA_Performed", "")
                    da_scenario = da_info.get("DA_Scenario", "")
                    additional_da = da_info.get("Additional_DA_Identification", [])
                    source_of_da = da_info.get("Source_of_DA", "")
                else:
                    logging.warning("⚠️ Warning: Could not parse DA JSON")
                    da_performed = ""
                    da_scenario = ""
                    additional_da = []
                    source_of_da = ""
            

            # Build final entry
            enhanced_entry = {
                **entry,
                "da_performed": da_performed,
                "da_scenario": da_scenario,
                "additional_da_identification": additional_da,
                "source_of_da": source_of_da
            }
            
            return enhanced_entry

        except Exception as e:
            logging.error(f"Error generating data analytics: {e}")
            return {
                **entry,
                "da_performed": "",
                "da_scenario": "",
                "additional_da_identification": [],
                "source_of_da": ""
            }
            
    def generate_inherent_risk_evaluations(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate inherent risk evaluations for all entries using parallel processing."""
        logging.info("📊 Generating inherent risk evaluations for all entries...")
        start_time = time.time()
        
        if not unified_data:
            logging.warning("⚠️ No data to process")
            return []
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
       
            for entry in unified_data:
                future = executor.submit(
                    self.generate_single_inherent_risk_evaluation,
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
                    self.evaluate_single_control_assessment,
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
                    self.generate_single_sample_size,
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
                    self.evaluate_single_tod,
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
    
    def generate_process_descriptions(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate detailed process descriptions for all entries using parallel processing."""
        logging.info("📝 Generating process descriptions for all entries...")
        start_time = time.time()
        
        if not unified_data:
            logging.warning("⚠️ No data to process")
            return []
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
            for entry in unified_data:
                future = executor.submit(
                    self.generate_single_process_description,
                    entry
                )
                future_to_entry[future] = entry
            
            for future in as_completed(future_to_entry):
                entry = future_to_entry[future]
                try:
                    enhanced_entry = future.result()
                    enhanced_data.append(enhanced_entry)
                except Exception as exc:
                    logging.error(f'Process description generation failed for entry {entry}: {exc}')
                    enhanced_data.append(entry)
        
        elapsed_time = time.time() - start_time
        logging.info(f"✅ Generated process descriptions for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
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
                    self.generate_single_data_analytics,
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
    
    
    def generate_checklists(self, final_data: List[Dict]):
        """Generate checklists for each process using optimized parallel processing"""
        logging.info("📝 Generating checklists with parallel processing...")
        start_time = time.time()
        
        if not final_data:
            logging.warning("⚠️ No data to process for checklists")
            return
                
        def process_single_checklist(item_data):
            """Process a single checklist item with enhanced error handling"""
            try:
                item_index, item = item_data
                context="\n".join([
                    item.get("control_description",""),
                    item.get("process_description",""),
                    item.get("risk_description","")
                ])
                # Step 1: Generate basic checklist using factory prompt
                # checklist_prompt = self.unified_prompts['textdb']["create_rcm_checklist_prompt"].format(
                #     context=[item.get('control_description', '')]
                # )
                checklist_prompt = self.unified_prompts['textdb']["create_rcm_checklist_prompt"].format(
                    context=context,
                    schema=_schema_json(AuditChecklistResponse)
                )
                checklist_response = self._generate_response(checklist_prompt, response_format='json', feature="CHECKLIST_CREATION")

                # Validate checklist response against schema
                validated_checklist = self.validate_with_schema(checklist_response, AuditChecklistResponse, "AuditChecklist")
                if validated_checklist:
                    checklist_json = json.dumps(validated_checklist)
                else:
                    checklist_json = self.extract_json_from_response(checklist_response)

                if not checklist_json:
                    return item_index, []

                # Step 2: Generate action steps using factory prompt
                action_steps_prompt = self.unified_prompts['textdb']["action_steps_rcm_prompt"].format(
                    checklist=checklist_json,
                    section_text=item,
                    schema=_schema_json(ChecklistStepsResponse)
                )
                action_steps_response = self._generate_response(action_steps_prompt, response_format='json', feature="CHECKLIST_CREATION")

                # Validate action steps response against schema
                validated_steps = self.validate_with_schema(action_steps_response, ChecklistStepsResponse, "ChecklistSteps")
                if validated_steps:
                    action_steps_json = json.dumps(validated_steps)
                else:
                    action_steps_json = self.extract_json_from_response(action_steps_response)

                if not action_steps_json:
                    return item_index, []

                # Step 3: Parse and combine results
                try:
                    action_steps = json.loads(action_steps_json) if isinstance(action_steps_json, str) else action_steps_json
                    checklist_data = json.loads(checklist_json) if isinstance(checklist_json, str) else checklist_json

                    combined_checklist = []

                    # Create lookup dictionary for O(1) matching
                    action_lookup = {}
                    for item_a in action_steps.get('checklist', []):
                        short_title = item_a.get('short_title', '')
                        if short_title:
                            action_lookup[short_title] = item_a

                    # Process checklist items
                    for item_b in checklist_data.get('checklist', []):
                        short_title = item_b.get('short_title', '')
                        if short_title and short_title in action_lookup:
                            item_a = action_lookup[short_title]
                            combined_item = {
                                'short_title': short_title,
                                'steps': item_a.get('steps_required', []),
                                'action_item': item_b.get('action_item', '')
                            }
                            combined_checklist.append(combined_item)
                        else:
                            # Include item even if no matching action found
                            combined_item = {
                                'short_title': short_title,
                                'steps': [],
                                'action_item': item_b.get('action_item', '')
                            }
                            combined_checklist.append(combined_item)

                    logging.debug(f"✅ Successfully processed checklist {item_index + 1} with {len(combined_checklist)} items")
                    return item_index, combined_checklist

                except json.JSONDecodeError as e:
                    logging.error(f"JSON parsing error for checklist {item_index + 1}: {e}")
                    return item_index, []

            except Exception as e:
                logging.error(f"Error processing checklist {item_index + 1}: {e}")
                import traceback
                logging.error(traceback.format_exc())
                return item_index, []

        # Process all items in parallel with optimized worker count
        optimal_workers = min(self.max_workers, len(final_data), 5)
        logging.info(f"🔧 Using {optimal_workers} workers for {len(final_data)} checklist items")

        with ThreadPoolExecutor(max_workers=optimal_workers) as executor:
            # Submit all tasks
            future_to_index = {
                executor.submit(process_single_checklist, (i, item)): i
                for i, item in enumerate(final_data)
            }
            
            # Collect results as they complete
            results = {}
            completed_count = 0
            
            for future in as_completed(future_to_index):
                try:
                    item_index, checklist = future.result(timeout=120)
                    results[item_index] = checklist
                    completed_count += 1
                    logging.info(f"✅ Completed checklist {item_index + 1}/{len(final_data)} ({completed_count}/{len(final_data)})")

                except Exception as e:
                    item_index = future_to_index[future]
                    logging.error(f"❌ Failed to process checklist {item_index + 1}: {e}")
                    results[item_index] = []
                    completed_count += 1
        
        # Apply results back to final_data in correct order
        total_checklist_items = 0
        for i, item in enumerate(final_data):
            checklist = results.get(i, [])
            item['checklist'] = checklist
            total_checklist_items += len(checklist)
        
        elapsed_time = time.time() - start_time
        logging.info(f"✅ Generated {len(final_data)} checklists with {total_checklist_items} total items in {elapsed_time:.2f} seconds")
        logging.info(f"📊 Average time per checklist: {elapsed_time/len(final_data):.2f} seconds")

    
    def generate_single_process_description(self, entry: Dict) -> Dict:
        """Generate process description for a single entry."""
        try:
            control_description = entry.get('control_description', '')
            sop_text = entry.get('page_content', '')
            
            process_desc_req = self.unified_prompts["textdb"]["process_description_prompt"].format_prompt(
                control_description=control_description,
                sop_text=sop_text,
                schema=_schema_json(ProcessDescription)
            ).to_string()
            
            process_desc_resp = self._generate_response(process_desc_req, response_format='json', feature="CHECKLIST_CREATION")

            # Validate response against schema
            validated_data = self.validate_with_schema(process_desc_resp, ProcessDescription, "ProcessDescription")
            if validated_data:
                process_description = validated_data.get("process_description", "")
                applications_used = validated_data.get("applications_used", "NA")
            else:
                # Fallback to safe_loads_json if schema validation fails
                process_data = self.safe_loads_json(process_desc_resp, "ProcessDescription")
                if process_data:
                    desc = process_data[0] if isinstance(process_data, list) else process_data
                    process_description = desc.get("process_description", "")
                    applications_used = desc.get("applications_used", "NA")
                else:
                    process_description = ""
                    applications_used = "NA"
            
            # Add both process description and applications used to entry
            enhanced_entry = {
                **entry, 
                "process_description": process_description,
                "applications_used": applications_used  # NEW: Add applications_used field
            }
            
            return enhanced_entry

        except Exception as e:
            logging.error(f"Error generating process description: {e}")
            return entry
        
    def _get_default_enhanced_metadata(self) -> Dict:
        """Get default enhanced metadata when parsing fails."""
        return {
            "control_nature": "Preventive",  # Preventive/Detective/Corrective
            "control_type": "Manual",        # Manual/Semi-Automated/Automated
            "frequency": "Ongoing",         # Changed from "Monthly" to "Ongoing" as default
            "financial_statement_assertions": ["Accuracy", "Completeness"]
        }
        
    def _parse_enhanced_control_metadata(self, meta_resp: str, page_content: str = '', applications_used: str = 'NA') -> Dict:
        try:
            def _normalize_scalar(value, default: str = "") -> str:
                """Normalize list/None/scalar values to a comparable string."""
                if value is None:
                    return default
                if isinstance(value, list):
                    for item in value:
                        item_str = str(item).strip()
                        if item_str:
                            return item_str
                    return default
                return str(value).strip() if str(value).strip() else default

            # First attempt schema validation
            validated_data = self.validate_with_schema(meta_resp, ControlMetadataEnhancedResponse, "EnhancedControlMetadata")
            if validated_data:
                metadata_list = validated_data if isinstance(validated_data, list) else validated_data.get('root', [])
            else:
                # Fallback to safe_loads_json if schema validation fails
                metadata_list = self.safe_loads_json(meta_resp, "EnhancedControlMetadata")

            if not metadata_list:
                logging.warning("EnhancedControlMetadata: No metadata found, using defaults")
                return self._get_default_enhanced_metadata()

            if isinstance(metadata_list, list) and metadata_list and all(isinstance(x, str) for x in metadata_list):
                logging.warning("EnhancedControlMetadata returned list of strings; mapping to financial_statement_assertions with default control attributes")
                default_meta = self._get_default_enhanced_metadata()
                return {
                    **default_meta,
                    "financial_statement_assertions": metadata_list
                }

            metadata = metadata_list[0]

            # 🔥 FIX: ensure metadata is a dict
            if not isinstance(metadata, dict):
                logging.error(f"Enhanced metadata not dict: {type(metadata)} — value={metadata}")
                return self._get_default_enhanced_metadata()

            # 🔥 NEW FIX: Detect malformed responses with wrong keys (e.g., consolidated_description)
            required_keys = {'control_nature', 'control_type', 'frequency', 'financial_statement_assertions'}
            metadata_keys = set(metadata.keys())

            # If metadata has completely different keys (like 'consolidated_description'), use defaults
            if not metadata_keys.intersection(required_keys):
                logging.warning(f"EnhancedControlMetadata: Response has invalid keys {metadata_keys}, expected {required_keys}. Using defaults.")
                return self._get_default_enhanced_metadata()

            normalized_metadata = {k.lower().replace(' ', '_'): v for k, v in metadata.items()}

            # ===== TASK 1: Frequency Handling =====
            extracted_frequency = _normalize_scalar(normalized_metadata.get("frequency", ""), "")

            if not extracted_frequency or extracted_frequency.lower() in ['na', 'n/a', 'not mentioned', 'not specified', '']:
                frequency = "Ongoing"
                logging.info("Frequency not mentioned in context, setting to 'Ongoing'")
            else:
                frequency = extracted_frequency
                logging.info(f"Frequency extracted from context: {frequency}")

            # ===== TASK 2: Control Type Based on Applications =====
            applications_used_normalized = _normalize_scalar(applications_used, "NA")
            if applications_used_normalized.lower() in ['na', 'n/a', 'not applicable', 'none', '']:
                control_type = "Manual"
                logging.info("No application used, setting control_type to 'Manual'")
            else:
                prompt_control_type = _normalize_scalar(normalized_metadata.get("control_type", "Manual"), "Manual")
                if prompt_control_type.lower() == "manual":
                    control_type = "Semi-Automated"
                    logging.info(f"Applications used ({applications_used_normalized}), upgrading from Manual to Semi-Automated")
                else:
                    control_type = prompt_control_type
                    logging.info(f"Applications used ({applications_used_normalized}), control_type: {control_type}")

            # ===== TASK 3: Control Nature - Handle slash/pipe-separated values =====
            prompt_control_nature = _normalize_scalar(normalized_metadata.get("control_nature", "Preventive"), "Preventive")

            # NEW: Handle pipe/slash-separated values (e.g. "Detective|Corrective" or "Detective/Corrective") — take first
            if '|' in str(prompt_control_nature):
                prompt_control_nature = str(prompt_control_nature).split('|')[0].strip()
                logging.warning(f"Control nature had pipe-separated values, using first: {prompt_control_nature}")
            elif '/' in str(prompt_control_nature):
                prompt_control_nature = str(prompt_control_nature).split('/')[0].strip()
                logging.warning(f"Control nature had slash-separated values, using first: {prompt_control_nature}")

            # Validate control_nature is one of the allowed values
            valid_control_natures = ["preventive", "detective", "corrective"]
            if str(prompt_control_nature).lower() in valid_control_natures:
                control_nature = prompt_control_nature
            else:
                logging.warning(f"Invalid control_nature '{prompt_control_nature}', defaulting to 'Preventive'")
                control_nature = "Preventive"

            return {
                "control_nature": control_nature,
                "control_type": control_type,
                "frequency": frequency,
                "financial_statement_assertions": normalized_metadata.get("financial_statement_assertions", [])
            }

        except Exception as e:
            logging.error(f"Error parsing enhanced control metadata: {e}")
            return self._get_default_enhanced_metadata()
        
    def _generate_single_metadata(self, entry: Dict) -> Dict:
        """Generate metadata for a single control entry."""
        try:
            control_description = entry.get('control_description', '')
            page_content = entry.get('page_content', '')
            applications_used = entry.get('applications_used', 'NA')

            risk_context = f"""
            Risk Type: {entry.get('risk_type', '')}
            Risk Description: {entry.get('risk_description', '')}
            Process Context: {entry.get('process_name', '')} - {entry.get('subprocess_name', '')}
            """
            
            meta_req = self.unified_prompts["textdb"]["enhanced_metadata_prompt"].format_prompt(
                control_description=control_description,
                risk_context=risk_context,
                schema=_schema_json(ControlMetadataEnhancedResponse)
            ).to_string()
            
            meta_resp = self._generate_response(meta_req, response_format='json_array', feature="CHECKLIST_CREATION")
            metadata = self._parse_enhanced_control_metadata(meta_resp, page_content, applications_used)

            enhanced_entry = {**entry, **metadata}
            
            return enhanced_entry
            
        except Exception as e:
            logging.error(f"Error in metadata generation: {e}")
            return entry
        
    def generate_enhanced_metadata(self, unified_data: List[Dict]) -> List[Dict]:
        """Generate enhanced metadata for each control using parallel processing."""
        logging.info("⚙️ Generating enhanced metadata for controls...")
        start_time = time.time()
        
        enhanced_data = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_entry = {}
            
            for entry in unified_data:
                future = executor.submit(
                    self._generate_single_metadata,
                    entry
                )
                future_to_entry[future] = entry
            
            for future in as_completed(future_to_entry):
                entry = future_to_entry[future]
                try:
                    enhanced_entry = future.result()
                    enhanced_data.append(enhanced_entry)
                except Exception as exc:
                    logging.error(f'Metadata generation failed for entry {entry}: {exc}')
                    enhanced_data.append(entry)
        
        elapsed_time = time.time() - start_time
        logging.info(f"✅ Generated enhanced metadata for {len(enhanced_data)} entries in {elapsed_time:.2f} seconds")
        return enhanced_data