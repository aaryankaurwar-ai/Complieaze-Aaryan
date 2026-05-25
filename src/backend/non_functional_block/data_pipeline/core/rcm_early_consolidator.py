"""
RCM Early-Stage Consolidator Module

Performs early-stage consolidation after Step 3 (process description generation)
based on embedding-based cosine similarity (90% threshold) on process_description field.

Uses cosine similarity for fast similarity detection and LLM for intelligent field merging.

Fields available after Step 3 (BEFORE Step 2 risk evaluation):
- process_name
- subprocess_name
- risk_description
- risk_type
- control_description
- process_description (generated in Step 3)
- applications_used (generated in Step 3)
- page_content, page_number, original_data

NOTE: Risk scores (likelihood_of_occurrence_score, impact_of_occurrence_score,
inherent_risk_score, inherent_risk_rating) are NOT available during consolidation.
They are calculated in Step 2 AFTER consolidation on the merged descriptions.
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


class RCMEarlyStageConsolidator:
    """
    Early-stage consolidator for RCM processes after Step 3.

    Uses cosine similarity for fast similarity detection and LLM for intelligent field merging.
    Only handles core fields available before enrichment steps (Steps 4-9).

    Consolidation Strategy:
    - Primary matching method: Embedding-based cosine similarity on process_description
    - Similarity threshold: 90% (0.90) with 0.05% buffer for boundary cases (effective: 89.95%)
    - LLM-based semantic merging for text fields (risk, control, subprocess)
    - Preserves all fields for downstream enrichment steps
    """

    # SIMILARITY_THRESHOLD = 0.90  # 90% threshold for cosine similarity
    # SIMILARITY_BUFFER = 0.005    # 0.5% buffer for boundary cases (effective threshold: 85%)

    def __init__(self, embedding_model, generator, config: Optional[Dict[str, Any]] = None) -> None:
        """
        Initialize the early-stage consolidator.

        Args:
            embedding_model: Azure OpenAI embeddings for computing process description embeddings
            generator: LLM generator instance for semantic merging of text fields
            config: Optional configuration dictionary
        """
        self.embedding_model = embedding_model
        self.generator = generator
        self.config = config or {}
        self.max_workers = self.config.get('RCM_CONFIGURATION', {}).get('MAX_WORKERS', 5)
        self.similarity_threshold = self.config.get('RCM_CONFIGURATION', {}).get('SIMILARITY_THRESHOLD', 0.90)
        self.similarity_buffer = self.config.get('RCM_CONFIGURATION', {}).get('SIMILARITY_BUFFER', 0.005)
        
    def consolidate_processes(self, processes: List[Dict], return_mapping: bool = False):
        """
        Consolidate processes based on process_description similarity.

        Args:
            processes: List of process dictionaries after Step 3
            return_mapping: If True, returns (consolidated_processes, consolidation_mapping)

        Returns:
            If return_mapping=False: List of consolidated processes
            If return_mapping=True: Tuple of (consolidated_processes, consolidation_mapping)
        """
        if not processes or len(processes) <= 1:
            if return_mapping:
                mapping = {f"consolidated_process_{i+1}": [i+1] for i in range(len(processes))}
                return processes, mapping
            return processes

        logger.info("🔍 Computing process description similarities and consolidating similar processes...")
        logger.info(f"similarity threshold: {self.similarity_threshold}")
        logger.info(f"similarity buffer: {self.similarity_buffer}")

        effective_threshold = self.similarity_threshold - self.similarity_buffer
        logger.info(f"🔄 Starting early-stage consolidation for {len(processes)} processes (threshold: {effective_threshold:.2%} with {self.similarity_buffer:.2%} buffer)...")

        try:
            # Add serial numbers to original processes for tracking
            for i, proc in enumerate(processes, 1):
                proc['_original_sr_no'] = i

            # Step 1: Compute embeddings for all processes
            embeddings = self._compute_embeddings(processes)

            # Step 2: Find similarity clusters using cosine similarity
            clusters, cluster_similarities = self._find_similarity_clusters(processes, embeddings)

            # Step 3: Consolidate each cluster
            consolidated_processes = []
            consolidation_mapping = {}
            consolidation_count = 0
            cluster_number = 0
            consolidated_sr_no = 0

            for cluster_idx, cluster in enumerate(clusters):
                consolidated_sr_no += 1

                # Get original serial numbers from this cluster
                original_sr_nos = [proc.get('_original_sr_no', 0) for proc in cluster]

                if len(cluster) > 1:
                    cluster_number += 1
                    avg_similarity = cluster_similarities[cluster_idx]
                    logger.info(f"\n  📦 ========== CLUSTER {cluster_number}: Consolidating {len(cluster)} similar processes (avg similarity: {avg_similarity:.2%}) ==========")

                    # Show BEFORE consolidation
                    logger.info(f"  BEFORE CONSOLIDATION - {len(cluster)} processes:")
                    for i, proc in enumerate(cluster, 1):
                        logger.info(f"    [{i}] Original Sr. No: {proc.get('_original_sr_no', 'N/A')}")
                        logger.info(f"        Process: {proc.get('process_name', 'N/A')}")
                        logger.info(f"        Subprocess: {proc.get('subprocess_name', 'N/A')}")
                        logger.info(f"        Risk: {proc.get('risk_description', 'N/A')[:100]}...")
                        logger.info(f"        Process Desc: {proc.get('process_description', 'N/A')[:100]}...")
                        logger.info("")

                    consolidation_count += len(cluster) - 1
                    merged_process = self._consolidate_cluster(cluster)

                    # Show AFTER consolidation
                    logger.info("  AFTER CONSOLIDATION - 1 merged process:")
                    logger.info(f"    Consolidated Sr. No: {consolidated_sr_no}")
                    logger.info(f"    Process: {merged_process.get('process_name', 'N/A')}")
                    logger.info(f"    Subprocess: {merged_process.get('subprocess_name', 'N/A')}")
                    logger.info(f"    Risk: {merged_process.get('risk_description', 'N/A')[:100]}...")
                    logger.info(f"    Process Desc: {merged_process.get('process_description', 'N/A')[:100]}...")

                    logger.info("\n  📝 CONSOLIDATION ACTIONS:")
                    logger.info(f"    • Original processes merged: {original_sr_nos}")
                    logger.info(f"    • Risk descriptions: {len([p for p in cluster if p.get('risk_description')])} merged using LLM")
                    logger.info(f"    • Control descriptions: {len([p for p in cluster if p.get('control_description')])} merged using LLM")
                    logger.info(f"    • Subprocess names: {len(list(dict.fromkeys([p.get('subprocess_name') for p in cluster if p.get('subprocess_name')])))} unique values merged using LLM")
                    logger.info("    • Applications: Merged and deduplicated")
                    logger.info("    • Risk scores: Will be calculated in Step 2 (after consolidation)")
                    logger.info(f"  ========== END CLUSTER {cluster_number} ==========\n")

                    merged_process['_consolidated_sr_no'] = consolidated_sr_no
                    consolidated_processes.append(merged_process)
                else:
                    # Single process, no consolidation needed
                    single_process = cluster[0]
                    single_process['_consolidated_sr_no'] = consolidated_sr_no
                    consolidated_processes.append(single_process)

                # Track mapping
                consolidation_mapping[f"consolidated_process_{consolidated_sr_no}"] = original_sr_nos

            # Summary statistics
            unique_processes = len([c for c in clusters if len(c) == 1])
            logger.info("\n" + "="*80)
            logger.info("📊 EARLY-STAGE CONSOLIDATION SUMMARY:")
            logger.info(f"  • Total input processes: {len(processes)}")
            logger.info(f"  • Processes consolidated: {len([c for c in clusters if len(c) > 1])} clusters with {consolidation_count + len([c for c in clusters if len(c) > 1])} processes")
            logger.info(f"  • Processes kept as-is: {unique_processes} (no similar processes found)")
            logger.info(f"  • Total output processes: {len(consolidated_processes)}")
            logger.info(f"  • Duplicates merged: {consolidation_count}")
            logger.info("="*80 + "\n")

            # Log mapping if requested
            if return_mapping:
                logger.info("📋 EARLY CONSOLIDATION MAPPING:")
                for consolidated_key, original_list in consolidation_mapping.items():
                    if len(original_list) > 1:
                        logger.info(f"  {consolidated_key}: {original_list} (MERGED)")
                    else:
                        logger.info(f"  {consolidated_key}: {original_list} (unchanged)")
                logger.info("")

            if return_mapping:
                return consolidated_processes, consolidation_mapping
            return consolidated_processes

        except Exception as e:
            logger.error(f"❌ Error during early-stage consolidation: {e}")
            logger.exception(e)
            if return_mapping:
                mapping = {f"consolidated_process_{i+1}": [i+1] for i in range(len(processes))}
                return processes, mapping
            return processes

    def _compute_embeddings(self, processes: List[Dict]) -> np.ndarray:
        """Compute embeddings for all process_description fields."""
        if not self.embedding_model:
            raise ValueError("Embedding model is not available")

        logger.info(f"  Computing embeddings for {len(processes)} process descriptions...")

        texts = [proc.get('process_description', '') for proc in processes]

        # Filter out empty texts
        valid_indices = [i for i, text in enumerate(texts) if text.strip()]
        valid_texts = [texts[i] for i in valid_indices]

        if not valid_texts:
            raise ValueError("No valid process descriptions found for embedding")

        # Compute embeddings
        embeddings = self.embedding_model.embed_documents(valid_texts)

        # Convert to numpy array
        embeddings_array = np.array(embeddings)

        logger.info(f"  ✅ Computed {len(embeddings_array)} embeddings (shape: {embeddings_array.shape})")
        return embeddings_array

    def _find_similarity_clusters(self, processes, embeddings):
        """Find clusters of similar processes based on cosine similarity of embeddings."""
        n = len(processes)
        similarity_matrix = cosine_similarity(embeddings)

        visited = set()
        clusters = []
        cluster_similarities = []

        for i in range(n):
            if i in visited:
                continue

            # Start new cluster
            cluster = [processes[i]]
            visited.add(i)
            similarities = []

            # Find all similar processes
            for j in range(i + 1, n):
                if j in visited:
                    continue

                similarity = similarity_matrix[i][j]
                # Use threshold with buffer to handle boundary cases (e.g., 89.99% with 90% threshold)
                effective_threshold = self.similarity_threshold - self.similarity_buffer
                if similarity >= effective_threshold:
                    cluster.append(processes[j])
                    visited.add(j)
                    similarities.append(similarity)

            clusters.append(cluster)
            avg_similarity = sum(similarities) / len(similarities) if similarities else 1.0
            cluster_similarities.append(avg_similarity)

        logger.info(f"  ✅ Found {len(clusters)} clusters ({len([c for c in clusters if len(c) > 1])} with duplicates)")
        return clusters, cluster_similarities

    def _consolidate_cluster(self, cluster: List[Dict]) -> Dict:
        """
        Consolidate a cluster of similar processes into a single process.

        Simple merging rules for early-stage fields:
        - process_name: Keep first
        - subprocess_name: Merge using LLM (semantic)
        - risk_description: Merge using LLM (semantic)
        - risk_type: Keep first
        - control_description: Merge using LLM (semantic)
        - process_description: Keep longest (most comprehensive)
        - applications_used: Merge and deduplicate
        - page_content, page_number: Keep from first entry

        NOTE: Risk scores are NOT handled here. They are calculated in Step 2
        after consolidation on the merged risk descriptions.
        """
        base_process = cluster[0].copy()

        # === KEEP FIRST ===
        # process_name, risk_type already from base_process

        # === SEMANTIC MERGE USING LLM ===

        # Subprocess names - merge using LLM
        subprocess_names = [
            p.get('subprocess_name', '')
            for p in cluster
            if p.get('subprocess_name', '').strip()
        ]
        subprocess_names = list(dict.fromkeys(subprocess_names))  # Deduplicate first
        if len(subprocess_names) > 1:
            logger.debug(f"    Merging {len(subprocess_names)} subprocess names using LLM...")
            base_process['subprocess_name'] = self._semantic_merge_texts(
                subprocess_names, field_name='subprocess_name'
            )
        elif subprocess_names:
            base_process['subprocess_name'] = subprocess_names[0]

        # Risk description - merge using LLM
        risk_descriptions = [
            p.get('risk_description', '')
            for p in cluster
            if p.get('risk_description', '').strip()
        ]
        if len(risk_descriptions) > 1:
            logger.debug(f"    Merging {len(risk_descriptions)} risk descriptions using LLM...")
            base_process['risk_description'] = self._semantic_merge_texts(
                risk_descriptions, field_name='risk_description'
            )
        elif risk_descriptions:
            base_process['risk_description'] = risk_descriptions[0]

        # Control description - merge using LLM
        control_descriptions = [
            p.get('control_description', '')
            for p in cluster
            if p.get('control_description', '').strip()
        ]
        if len(control_descriptions) > 1:
            logger.debug(f"    Merging {len(control_descriptions)} control descriptions using LLM...")
            base_process['control_description'] = self._semantic_merge_texts(
                control_descriptions, field_name='control_description'
            )
        elif control_descriptions:
            base_process['control_description'] = control_descriptions[0]

        # Process description - keep longest (most comprehensive)
        process_descriptions = [
            (p.get('process_description', ''), len(p.get('process_description', '')))
            for p in cluster
        ]
        longest_process_desc = max(process_descriptions, key=lambda x: x[1])[0]
        if longest_process_desc:
            base_process['process_description'] = longest_process_desc

        # === MERGE APPLICATIONS USED ===
        apps_used_raw = []
        for p in cluster:
            apps = p.get('applications_used', '')
            if apps:
                # Handle list format
                if isinstance(apps, list):
                    apps_used_raw.extend(apps)
                # Handle string format
                else:
                    apps_used_raw.append(str(apps))

        apps_used = list(dict.fromkeys(apps_used_raw))  # Deduplicate
        base_process['applications_used'] = apps_used if apps_used else base_process.get('applications_used', [])

        # === RISK SCORES NOT HANDLED HERE ===
        # Risk scores (likelihood, impact, inherent_risk_score, inherent_risk_rating)
        # are calculated in Step 2 AFTER consolidation.
        # This ensures risk is evaluated on the comprehensive, merged descriptions.

        return base_process

    def _semantic_merge_texts(self, texts: List[str], field_name: str) -> str:
        """
        Use LLM to semantically merge multiple text descriptions into one.

        Args:
            texts: List of text descriptions to merge
            field_name: Name of the field (risk_description, control_description, subprocess_name)

        Returns:
            Single merged text
        """
        if not texts:
            return ""

        if len(texts) == 1:
            return texts[0]

        # Use the consolidation prompt logic from Step 10
        numbered_texts = "\n".join([f"{i+1}. {text}" for i, text in enumerate(texts)])

        if field_name == 'risk_description':
            prompt = f"""You are consolidating duplicate risk descriptions in a Risk Control Matrix (RCM).

The following risk descriptions are semantically similar and refer to the same underlying risk:

{numbered_texts}

Your task: Write ONE comprehensive, consolidated risk description that captures all the key points from the above descriptions.

Requirements:
- The consolidated description should be concise yet complete
- Avoid redundancy - don't repeat the same concept multiple times
- Maintain professional audit/risk management language
- Focus on the WHAT (what can go wrong) and IMPACT (consequences)
- Combine similar concepts into unified statements
- Output ONLY the consolidated description, no additional commentary, no quotation marks

Consolidated Risk Description:"""

        elif field_name == 'control_description':
            prompt = f"""You are consolidating duplicate control descriptions in a Risk Control Matrix (RCM).

The following control descriptions are semantically similar and refer to the same control mechanism:

{numbered_texts}

Your task: Write ONE comprehensive, consolidated control description that captures all the key control activities mentioned above.

Requirements:
- The consolidated description should clearly explain HOW the control mitigates the risk
- Include all unique control steps/activities mentioned across the descriptions
- Avoid redundancy - merge similar steps into one
- Maintain professional audit/risk management language
- Use active voice (e.g., "The system validates..." not "Validation is performed...")
- Output ONLY the consolidated description, no additional commentary, no quotation marks

Consolidated Control Description:"""

        elif field_name == 'subprocess_name':
            prompt = f"""You are consolidating duplicate subprocess names in a Risk Control Matrix (RCM).

The following subprocess names are semantically similar and refer to the same subprocess:

{numbered_texts}

Your task: Write ONE concise subprocess name that best represents all the above variations.

Requirements:
- The consolidated name should be 3-8 words maximum
- Capture the essence of what all variations describe
- Use standard business process terminology
- Be specific enough to distinguish from other subprocesses
- Use title case (e.g., "Payment Authorization and Approval")
- Output ONLY the consolidated subprocess name, no additional commentary, no quotation marks

Consolidated Subprocess Name:"""

        else:
            # Generic fallback
            prompt = f"""Consolidate the following {field_name} entries into one comprehensive entry:

{numbered_texts}

Provide a single, consolidated version that captures all unique information.
Output ONLY the consolidated text, no additional commentary, no quotation marks.

Consolidated {field_name}:"""

        try:
            response = self.generator.generate_response(
                prompt,
                response_format = 'json',
                feature="CHECKLIST_CREATION"
            )
            # Clean up response
            merged_text = response.strip().strip('"').strip("'")
            return merged_text
        except Exception as e:
            logger.warning(f"    ⚠️ Error merging {field_name} using LLM: {e}, using longest text")
            # Fallback: return longest text
            return max(texts, key=len)

    def _safe_int(self, value) -> int:
        """Safely convert value to integer."""
        try:
            return int(float(value)) if value else 0
        except (ValueError, TypeError):
            return 0
