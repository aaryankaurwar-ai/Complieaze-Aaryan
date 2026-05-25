"""module for RCM command functionality."""

from datetime import datetime
from typing import Optional
import logging
import uuid
from threading import Thread, Lock
import pytz

from flask import jsonify, request
from src.backend.core.command import DZCommand
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.non_functional_block.data_pipeline.core.handler import (
    rcm_processor_handler,
    prompt_factory_handler,
)

from src.backend.utils.create_metadata import create_metadata
from src.backend.utils.batch_utils import update_batch_id_list, normalize_batch_id_to_list

class Rcm(DZCommand):
    """
    Represents the RCM command class.
    Extracts the risk_control_matrix exactly like auditor_checklist,
    without cleaning or filtering.
    """

    base_query = "SELECT d.meta FROM docmeta d WHERE (d.meta->>'{field}' = '{value}'"

    # ------------------------------------------------------------------------------------
    # Utility methods
    # ------------------------------------------------------------------------------------
    def sanitize_input(self, value: str) -> str:
        """Sanitize user input to prevent SQL injection.

        This method escapes dangerous characters and removes SQL keywords
        to prevent injection attacks. For robust protection, parameterized
        queries should be used when possible.
        """
        if value is None:
            return ""
        # Convert to string if not already
        value = str(value)
        # Remove null bytes
        value = value.replace('\x00', '')
        # Escape single quotes by doubling them (SQL standard escaping)
        value = value.replace("'", "''")
        # Remove backslashes that could be used for escape sequences
        value = value.replace("\\", "")
        # Remove semicolons to prevent statement termination
        value = value.replace(";", "")
        # Remove SQL comment sequences
        value = value.replace("--", "")
        value = value.replace("/*", "")
        value = value.replace("*/", "")
        return value

    def sanitize_regulator_list(self, regulator_list: list) -> str:
        """Sanitize a list of regulators for use in SQL IN clause.

        Args:
            regulator_list: List of regulator strings

        Returns:
            Sanitized string ready for SQL IN clause (without outer quotes)
        """
        if not regulator_list:
            return self.sanitize_input("rbi")
        sanitized = [self.sanitize_input(r) for r in regulator_list]
        return "', '".join(sanitized)

    def build_query(self, field: str, value: str) -> str:
        sanitized_value = self.sanitize_input(value)
        return self.base_query.format(field=field, value=sanitized_value)

    def convert_date_format(self, date_str):
        if date_str is None:
            return None
        try:
            return datetime.strptime(date_str, "%d-%m-%Y").strftime("%d-%m-%Y")
        except Exception as e:
            logging.error(f"Date conversion failed for {date_str}: {e}")
            return date_str

    def append_batch_id_with_metadata(self, doc_id, new_batch_id, regulator, timestamp=None, rcm_name=None):
        """
        Append new_batch_id with timestamp and rcm_name using batch_utils.
        Uses the update_batch_id_list utility for consistency with chatbot.py

        Args:
            doc_id: Document ID
            new_batch_id: New batch_id to append
            regulator: Regulator name (string)
            timestamp: Optional timestamp for this batch (rcm_creation_date)
            rcm_name: Optional RCM name for this batch

        Returns:
            Updated list of batch_ids
        """
        try:
            updated_batch_ids = update_batch_id_list(
                pdf_id=doc_id,
                new_batch_id=new_batch_id,
                text_db=self.text_db,
                regulator=regulator,
                timestamp=timestamp,
                rcm_name=rcm_name
            )
            return updated_batch_ids
        except Exception as e:
            logging.error(f"Error appending batch_id for document {doc_id}: {e}")
            # Fallback to simple list append if update fails
            batch_id_list = normalize_batch_id_to_list(None)
            if new_batch_id not in batch_id_list:
                batch_id_list.append(new_batch_id)
            return batch_id_list

    # @access_required()
    def run(self, context_document: Optional[str] = None, context_date: Optional[str] = None, **kwargs):

        try:
            session = kwargs["session"]
            if session is None:
                regulator_list = ["rbi"]
            else:
                if "topics" not in session:
                    session["topics"] = None
                    regulator_list = ["rbi"]
                else:
                    regulator_list = session["topics"]
                    if regulator_list is None or len(regulator_list) == 0:
                        regulator_list = ["rbi"]
                    else:
                        if len(regulator_list) > 1:
                            regulator_list.sort()
                        regulator_list = [i.replace(" ", "_").lower() for i in regulator_list]
            # Sanitize regulators to prevent SQL injection
            regulators = self.sanitize_regulator_list(regulator_list)
            cfg = kwargs["cfg"]
            domain = cfg["DOMAIN"]
            generator = kwargs.get("generator")
            statedb_manager = kwargs.get("statedb_manager")
            upload_cfg = kwargs.get("upload_cfg")

            prompt_factory = prompt_factory_handler(config=upload_cfg)
            prompts = prompt_factory.get_prompts(cfg)

            # --------------------------------------------------------------------------------
            # Extract doc_id or circular number
            # --------------------------------------------------------------------------------
            
            user_input = kwargs.get("user_input")
            document_type = kwargs.get("document_type")

            # Check if doc_id is provided directly from kwargs or request
            document_id_from_request = kwargs.get("doc_id")
            if not document_id_from_request:
                try:
                    document_id_from_request = request.json.get("doc_id") or request.json.get("id")
                except Exception:
                    print("No doc id in request", flush=True)

            metadatas = []
            rcm_title = None

            # Try to get rcm_title from request
            try:
                rcm_title = request.json.get("rcm_title")
            except Exception:
                print("No rcm title in request", flush=True)

            # If rcm_title not provided, extract from user_input ("/rcm <title>")
            if not rcm_title and user_input:
                if isinstance(user_input, list) and len(user_input) > 1:
                    # user_input is array like ["/rcm", "mixing", "title"]
                    rcm_title = " ".join(user_input[1:])
                elif isinstance(user_input, str):
                    # user_input is string like "/rcm mixing title"
                    parts = user_input.strip().split(maxsplit=1)
                    if len(parts) > 1:
                        rcm_title = parts[1]

            # If doc_id is provided, fetch document directly by ID
            if document_id_from_request:
                logging.info(f"RCM command - Document ID provided: {document_id_from_request}")

                # Check if multiple document IDs are provided (comma-separated)
                document_ids = [doc_id.strip() for doc_id in document_id_from_request.split(',')]

                if len(document_ids) > 1:
                    # Multiple documents - fetch all and process as batch
                    logging.info(f"Multiple document IDs provided: {len(document_ids)} documents")

                    # Build query to fetch all documents using parameterized query
                    query_multiple = "SELECT meta,regulator FROM docmeta WHERE meta->>'id' = ANY(:doc_ids) AND regulator = ANY(:regulators);"
                    print("Executing query for multiple IDs", flush=True)
                    metadatas = self.text_db.execute_query(query_multiple, params={
                        'doc_ids': document_ids,
                        'regulators': regulator_list
                    })

                    if len(metadatas) < 1:
                        error_message = "No documents found for the provided IDs"
                        return jsonify(
                            {
                                "content_type": "DzTextUiComponent",
                                "content": {
                                    "asstresponse": error_message,
                                },
                            },
                        )

                    # Check if all requested documents were found
                    found_ids = [meta["meta"]["id"] for meta in metadatas]
                    missing_ids = [doc_id for doc_id in document_ids if doc_id not in found_ids]
                    if missing_ids:
                        logging.warning(f"Some documents not found: {missing_ids}")

                    print(f"Found {len(metadatas)} documents out of {len(document_ids)} requested", flush=True)

                else:
                    # Single document - existing logic using parameterized query
                    query_by_id = "SELECT meta,regulator FROM docmeta  WHERE meta->>'id' = :doc_id AND regulator = ANY(:regulators);"
                    print("Executing query by ID", flush=True)
                    metadatas = self.text_db.execute_query(query_by_id, params={
                        'doc_id': document_id_from_request,
                        'regulators': regulator_list
                    })

                    if len(metadatas) < 1:
                        # Try to get circular_number for user-friendly error message
                        circular_number_for_error = None
                        if user_input and len(user_input) > 1:
                            circular_number_for_error = " ".join(user_input[1:])
                        elif context_document:
                            circular_number_for_error = context_document
                        else:
                            try:
                                circular_number_for_error = request.json.get("context_document")
                            except Exception:
                                print("No context document in request", flush=True)

                        error_message = f"No document found for {circular_number_for_error}" if circular_number_for_error else "No document found"
                        return jsonify(
                            {
                                "content_type": "DzTextUiComponent",
                                "content": {
                                    "asstresponse": error_message,
                                },
                            },
                        )
                # Skip circular_number search since we found the document by ID
            else:
                # Fallback to circular_number search (existing logic)
                if user_input and len(user_input) > 1:
                    circular_number = " ".join(user_input[1:])
                elif context_document:
                    circular_number = context_document
                else:
                    circular_number = session.get("context_document")

                try:
                    circular_number = request.json["context_document"]
                except Exception:
                    print("No context document in request", flush=True)

                if not circular_number:
                    return jsonify({"asstresponse": "Error: No context provided."})

                circular_number = circular_number.replace(" ", "").strip()
                logging.info(f"RCM command - Circular number: {circular_number}")

                if context_date is not None:
                    query1 = """SELECT d.meta,d.regulator FROM docmeta d WHERE
                        (d.meta->>'norm_number' = :circular_number OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%' || :circular_number || '%')
                        AND d.meta->>'date' = :context_date AND regulator = ANY(:regulators);"""
                    metadatas = self.text_db.execute_query(query1, params={
                        'circular_number': circular_number,
                        'context_date': context_date,
                        'regulators': regulator_list
                    })
                    if len(metadatas) < 1:
                        try:
                            context_date = self.convert_date_format(context_date)
                        except Exception:
                                return jsonify(
                                {
                                    "content_type": "DzTextUiComponent",
                                    "content": {
                                        "asstresponse": "Only pass a date with the circular number, do not pass anything else.",
                                    },
                                },
                            )
                        query2 = """SELECT d.meta,d.regulator FROM docmeta d WHERE
                            (d.meta->>'norm_number' = :circular_number OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%' || :circular_number || '%')
                            AND d.meta->>'date' = :context_date AND regulator = ANY(:regulators);"""
                        metadatas = self.text_db.execute_query(query2, params={
                            'circular_number': circular_number,
                            'context_date': context_date,
                            'regulators': regulator_list
                        })
                else:
                    query3 = """SELECT d.meta,d.regulator FROM docmeta d WHERE
                        (d.meta->>'norm_number' = :circular_number OR REPLACE(d.meta->>'circular_number', ' ', '') LIKE '%' || :circular_number || '%')
                        AND regulator = ANY(:regulators);"""
                    metadatas = self.text_db.execute_query(query3, params={
                        'circular_number': circular_number,
                        'regulators': regulator_list
                    })

                if len(metadatas) < 1:
                    query4 = """SELECT d.meta,d.regulator FROM docmeta d WHERE
                        (d.meta->>'norm_subject' = :circular_number OR REPLACE(d.meta->>'subject', ' ', '') LIKE '%' || :circular_number || '%')
                        AND regulator = ANY(:regulators);"""
                    metadatas = self.text_db.execute_query(query4, params={
                        'circular_number': circular_number,
                        'regulators': regulator_list
                    })

            # Check if we have any results after all queries
            if len(metadatas) < 1:
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": f"No document found for circular number: {circular_number}",
                        },
                    },
                )


            # --------------------------------------------------------------------------------
            # Extract metadata & RCM - Handle multiple documents
            # --------------------------------------------------------------------------------
            # Check if we're dealing with multiple documents from the request
            is_multi_doc_request = document_id_from_request and ',' in document_id_from_request

            if is_multi_doc_request and len(metadatas) > 1:
                # Multiple documents requested - process as batch
                logging.info(f"Processing {len(metadatas)} documents as a batch")

                # Check if all documents have RCM already generated
                all_rcms_ready = True
                batch_rcms = []
                batch_titles = []
                batch_doc_ids = []
                batch_timestamps = []

                for meta_item in metadatas:
                    meta = meta_item["meta"]
                    rcm = meta.get("risk_control_matrix")

                    if rcm in (None, "", []):
                        all_rcms_ready = False
                        logging.info(f"Document {meta['id']} does not have RCM yet.")
                        break
                    else:
                        batch_rcms.append(rcm)
                        batch_titles.append(meta.get("subject", "Unknown"))
                        batch_doc_ids.append(meta["id"])
                        batch_timestamps.append(meta.get("checklist_timestamp", "No Date"))

                if all_rcms_ready:
                    # All RCMs are ready, concatenate and return
                    logging.info(f"All {len(metadatas)} RCMs are ready. Concatenating...")
                    combined_rcm = self._concatenate_batch_rcms(batch_rcms, batch_doc_ids)

                    # Get title with priority: rcm_title from user_input > rcm_name from doc > subject
                    first_meta = metadatas[0]["meta"]
                    if rcm_title:
                        combined_title = rcm_title
                    else:
                        combined_title = first_meta.get("rcm_name") or batch_titles[0]

                    # Create a pseudo batch_id from the document IDs
                    # Generate a persistent batch_id for this combination
                    import hashlib
                    sorted_ids = sorted(batch_doc_ids)
                    batch_id_for_display = hashlib.sha256(",".join(sorted_ids).encode()).hexdigest()[:16]

                    combined_doc_id = ",".join(batch_doc_ids)
                    combined_timestamp = batch_timestamps[0] if batch_timestamps else "No Date"
                    pdf_path = f"{domain}/pdf/{batch_doc_ids[0]}"

                    # Update metadata for each document with batch_id and rcm_name
                    # This ensures they appear correctly in the RCM browse view

                    # Generate timestamp once for all documents in this batch
                    rcm_creation_date = None
                    if rcm_title:
                        ist_timezone = pytz.timezone('Asia/Kolkata')
                        current_time_ist = datetime.now(ist_timezone)
                        rcm_creation_date = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')

                    for meta_item in metadatas:
                        meta = meta_item["meta"]
                        doc_id = meta["id"]

                        # Append batch_id with timestamp and rcm_name using batch_utils
                        try:
                            self.append_batch_id_with_metadata(
                                doc_id=doc_id,
                                new_batch_id=batch_id_for_display,
                                regulator=regulator_list[0] if regulator_list else "rbi",
                                timestamp=rcm_creation_date,
                                rcm_name=rcm_title
                            )

                            # Also update upload_type
                            statedb_manager.update_docmeta(
                                doc_id=doc_id,
                                meta={"upload_type": "user_batch"},
                                regulator=regulators
                            )
                            logging.info(f"Updated batch metadata for document {doc_id}")
                        except Exception as e:
                            logging.warning(f"Failed to update batch metadata for {doc_id}: {e}")

                    user_name = session.get("user_name", "Unknown User")
                    self.audit.audit_access({
                        "batch_processing": True,
                        "documents": batch_doc_ids,
                        "subject": combined_title
                    }, use_function_name_as_class_name=False)

                    regulator = metadatas[0].get("regulator", "")
                    return self.response_jsonify_rcm(
                        (combined_rcm, combined_title, pdf_path, combined_timestamp, combined_doc_id, batch_doc_ids, regulator)
                    )
                else:
                    # Not all RCMs are ready - need to generate
                    logging.info(f"Not all RCMs ready. Starting batch generation for {len(metadatas)} documents...")

                    # Generate batch_id for tracking
                    batch_id = str(uuid.uuid4())
                    task_id = str(uuid.uuid4())

                    # Extract user_name from session before starting thread (to avoid request context issues)
                    user_name = session.get("user_name", "Unknown User")

                    # Store batch information
                    # Use rcm_title if provided, otherwise create a descriptive subject
                    batch_subject = rcm_title if rcm_title else f"Batch RCM ({len(metadatas)} documents)"

                    batch_info = {
                        "batch_id": batch_id,
                        "document_ids": [meta["meta"]["id"] for meta in metadatas],
                        "rcm_title": rcm_title,
                        "document_type": document_type,
                        "subject": batch_subject,
                        "file_count": len(metadatas)
                    }

                    response = jsonify({
                        "message": f"Risk Control Matrix generation started for {len(metadatas)} documents. You will be notified when the processing is complete.",
                        "taskID": task_id,
                        "batch_id": batch_id,
                        "document_count": len(metadatas)
                    })

                    # Create upload entry with "accepted" status like upload_docs does
                    # Individual documents will have "rcm_processing" status
                    self.text_db.create_upload_entry(task_id, "accepted", batch_info)

                    # Start processing each document in a thread
                    Thread(target=self.process_batch_rcm, kwargs={
                        "metadatas": metadatas,
                        "batch_id": batch_id,
                        "task_id": task_id,
                        "document_type": document_type,
                        "statedb_manager": statedb_manager,
                        "regulators": regulators,
                        "regulator_list": regulator_list,
                        "cfg": cfg,
                        "prompts": prompts,
                        "generator": generator,
                        "rcm_title": rcm_title,
                        "user_name": user_name
                    }).start()

                    return response, 202

            # Single document processing or fallback to existing batch logic
            meta = metadatas[0]["meta"]
            batch_id = kwargs.get("batch_id")

            # Only auto-extract batch_id from metadata if batch_id was explicitly provided in request
            # or if doc_id was NOT provided (backward compatibility for circular_number search)
            # This prevents individual document views from showing batch RCM
            if batch_id is None and "batch_id" in meta and not document_id_from_request:
                batch_id_from_meta = meta.get("batch_id")
                # Handle both list and string formats (backward compatible)
                if isinstance(batch_id_from_meta, list) and len(batch_id_from_meta) > 0:
                    batch_id = batch_id_from_meta[0]  # Use first batch_id
                elif isinstance(batch_id_from_meta, str):
                    batch_id = batch_id_from_meta
                else:
                    batch_id = None

            # If batch_id exists, retrieve all documents in the batch
            if batch_id:
                print(f"Batch ID found: {batch_id}. Retrieving all RCMs in batch.", flush=True)
                # Updated query to handle both array and string batch_id formats using parameterized query
                batch_query = """
                    SELECT d.meta,d.regulator FROM docmeta d
                    WHERE (
                        (jsonb_typeof(d.meta->'batch_id') = 'array' AND d.meta->'batch_id' ? :batch_id)
                        OR (jsonb_typeof(d.meta->'batch_id') = 'string' AND d.meta->>'batch_id' = :batch_id)
                    )
                    AND regulator = ANY(:regulators);
                """
                batch_metadatas = self.text_db.execute_query(batch_query, params={
                    'batch_id': batch_id,
                    'regulators': regulator_list
                })

                if len(batch_metadatas) > 0:
                    print(f"Found {len(batch_metadatas)} documents in batch {batch_id}", flush=True)
                    # Check if all documents have RCM generated
                    all_rcms_ready = True
                    batch_rcms = []
                    batch_titles = []
                    batch_doc_ids = []
                    batch_timestamps = []

                    for batch_meta_item in batch_metadatas:
                        batch_meta = batch_meta_item["meta"]
                        batch_rcm = batch_meta.get("risk_control_matrix")

                        if batch_rcm in (None, "", []):
                            all_rcms_ready = False
                            print(f"Document {batch_meta['id']} in batch {batch_id} does not have RCM yet.", flush=True)
                            break
                        else:
                            batch_rcms.append(batch_rcm)
                            batch_titles.append(batch_meta.get("subject", "Unknown"))
                            batch_doc_ids.append(batch_meta["id"])
                            batch_timestamps.append(batch_meta.get("checklist_timestamp", "No Date"))

                    if all_rcms_ready:
                        print(f"All RCMs in batch {batch_id} are ready. Concatenating...", flush=True)
                        # Concatenate all RCMs
                        combined_rcm = self._concatenate_batch_rcms(batch_rcms, batch_doc_ids)

                        # Get title with priority: rcm_title from user_input > rcm_name from doc > subject
                        first_meta = batch_metadatas[0]["meta"]
                        if rcm_title:
                            combined_title = rcm_title
                        else:
                            combined_title = first_meta.get("rcm_name") or first_meta.get("subject") or batch_titles[0]

                        combined_doc_id = batch_id  # Use batch_id as the combined document ID
                        combined_timestamp = batch_timestamps[0] if batch_timestamps else "No Date"
                        pdf_path = f"{domain}/pdf/{batch_doc_ids[0]}"  # Use first document's path

                        user_name = session.get("user_name","Unknown User")
                        self.audit.audit_access({"batch_id":batch_id,"documents":batch_doc_ids,"subject":combined_title},use_function_name_as_class_name=False)

                        regulator = batch_metadatas[0].get("regulator", "")
                        return self.response_jsonify_rcm(
                            (combined_rcm, combined_title, pdf_path, combined_timestamp, combined_doc_id, batch_doc_ids, regulator)
                        )
                    else:
                        # Not all RCMs are ready, fall through to generate missing ones
                        print(f"Not all RCMs in batch {batch_id} are ready. Generating missing RCMs...", flush=True)
                        meta = metadatas[0]["meta"]
                        rcm = meta.get("risk_control_matrix")
                        document_id = meta["id"]
                        # Use rcm_name if available, otherwise fall back to subject
                        title = meta.get("rcm_name") or meta.get("subject")
                        timestamp = meta.get("checklist_timestamp", "No Date")
                        pdf_path = f"{domain}/pdf/{document_id}"
                        user_name = session.get("user_name","Unknown User")
                        metadata_obj = create_metadata(id=document_id, user_name=user_name, text_db=self.text_db)
                else:
                    # Fallback to single document processing
                    meta = metadatas[0]["meta"]
                    rcm = meta.get("risk_control_matrix")
                    document_id = meta["id"]
                    # Get title with priority: rcm_title from user_input > rcm_name from doc > subject
                    if rcm_title:
                        title = rcm_title
                    else:
                        title = meta.get("subject")
                    timestamp = meta.get("checklist_timestamp", "No Date")
                    pdf_path = f"{domain}/pdf/{document_id}"
                    user_name = session.get("user_name","Unknown User")
                    metadata_obj = create_metadata(id=document_id, user_name=user_name, text_db=self.text_db)
            else:
                # Single document processing (no batch)
                rcm = meta.get("risk_control_matrix")
                # print("RCM extraction result:", rcm)

                document_id = meta["id"]
                # Get title with priority: rcm_title from user_input > rcm_name from doc > subject
                if rcm_title:
                    title = rcm_title
                else:
                    title = meta.get("rcm_name") or meta.get("subject")
                timestamp = meta.get("checklist_timestamp", "No Date")
                pdf_path = f"{domain}/pdf/{document_id}"

                user_name = session.get("user_name","Unknown User")
                metadata_obj = create_metadata(id=document_id, user_name=user_name, text_db=self.text_db)

            # --------------------------------------------------------------------------------
            # If RCM exists → return
            # --------------------------------------------------------------------------------
            if rcm not in (None, "", []):
                logging.info("RCM found, returning existing RCM.")
                self.audit.audit_access({"document_id":document_id,"subject":title},use_function_name_as_class_name=False)
                regulator = metadatas[0].get("regulator", "")
                return self.response_jsonify_rcm(
                    (rcm, title, pdf_path, timestamp, document_id, None, regulator)
                )

            # --------------------------------------------------------------------------------
            # Check if RCM generation is already in progress
            # --------------------------------------------------------------------------------
            current_status = meta.get("status")
            if current_status in ["rcm_processing", "processing", "in_progress", "checklist_processing"]:
                logging.info(f"RCM generation already in progress for document {document_id} (status: {current_status})")
                return jsonify({
                    "message": "Risk Control Matrix generation is already in progress for this document. Please wait for it to complete.",
                    "status": "processing",
                    "document_id": document_id
                }), 202

            # --------------------------------------------------------------------------------
            # Else generate RCM async
            # --------------------------------------------------------------------------------
            logging.info("No RCM found, generating new RCM.")
            self.audit.audit_access({"document_id":document_id,"subject":title},use_function_name_as_class_name=False)
            task_id = str(uuid.uuid4())
            response = jsonify({
                "message": "Risk Control Matrix generation started. You will be notified when the processing is complete.",
                "taskID": task_id,
            })

            self.text_db.create_upload_entry(task_id, "accepted", {
                "id": document_id,
                "process_doc_type": "rcm",
                "subject": title,
                "rcm_name": rcm_title
            })

            # CRITICAL FIX: Create/update docmeta entry immediately so document appears in browse
            # This ensures the document is visible during processing, not just after completion
            try:
                statedb_manager.update_docmeta(
                    doc_id=str(document_id),
                    meta={
                        "status": "rcm_processing",
                        "upload_type": "user_single"
                    },
                    regulator=regulators
                )
                logging.info(f"Set initial processing status in docmeta for {document_id}")
            except Exception as e:
                logging.warning(f"Could not set initial processing status in docmeta: {e}")
                # Continue anyway - process_rcm will try again

            Thread(target=self.process_rcm, kwargs={
                "document_type": document_type,
                "doc_id": document_id,
                "statedb_manager": statedb_manager,
                "regulators": regulators,
                "document_id": document_id,
                "cfg": cfg,
                "prompts": prompts,
                "generator": generator,
                "meta": metadata_obj,
                "individual_rcm_name": rcm_title,  # Pass individual RCM name for single documents
                "task_id": task_id,
            }).start()

            return response, 202

        except Exception as e:
            logging.error(f"Exception in RCM command: {e}")
            print(f"ERROR in RCM command: {str(e)}", flush=True)
            import traceback
            logging.error(traceback.format_exc())
            print(traceback.format_exc(), flush=True)
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {"asstresponse": "Unable to retrieve RCM at this time."},
            })

    # ------------------------------------------------------------------------------------
    # Background RCM processor
    # ------------------------------------------------------------------------------------
    def process_rcm(self, document_type, doc_id, statedb_manager, regulators,
                    document_id, cfg, prompts, generator, meta, individual_rcm_name=None, task_id=None):

        try:
            # Update status to rcm_processing before starting RCM generation
            statedb_manager.update_docmeta(
                doc_id=str(meta["id"]),
                meta={"status": "rcm_processing"},
                regulator=regulators
            )
            
            if task_id:
                processing_metadata = meta.copy() if meta else {}
                processing_metadata.update({
                    "status": "rcm_processing",
                    "processing_type": "rcm",  # For check_status enhancement
                    "rcm_name": individual_rcm_name or meta.get("subject", "Unknown")  # For check_status enhancement
                })
                self.text_db.update_upload_status(task_id, "rcm_processing", processing_metadata)
                logging.info(f"Updated docupload status to 'rcm_processing' for task_id: {task_id}")
            

            file_text = statedb_manager.get_file_text(doc_id=document_id)

            rcm_handler = rcm_processor_handler(
                document_type=document_type,
                generator=generator,
                content=file_text,
                config=cfg,
                prompts=prompts,
                statedb_manager=statedb_manager,
                metadata=meta
            )

            rcm = rcm_handler.generate_rcm(
                document_type=document_type,
                doc_id=doc_id,
                statedb_manager=statedb_manager
            )

            # Add individual_rcm_name and rcm_creation_date to the metadata if provided
            if individual_rcm_name:
                ist_timezone = pytz.timezone('Asia/Kolkata')
                current_time_ist = datetime.now(ist_timezone)
                rcm_creation_date = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')
                rcm["individual_rcm_name"] = individual_rcm_name
                rcm["rcm_creation_date"] = rcm_creation_date

            # Mark status as completed after RCM generation
            rcm["status"] = "completed"

            updated = statedb_manager.update_docmeta(
                doc_id=str(meta["id"]),
                meta=rcm,
                regulator=regulators
            )

            # Update upload status to completed
            if task_id:
                completion_metadata = meta.copy() if meta else {}
                completion_metadata.update({
                    "process_doc_type": "rcm",  # For check_status to identify processing type
                    "rcm_name": individual_rcm_name or meta.get("subject", "Unknown")
                })
                self.text_db.update_upload_status(task_id, "completed", completion_metadata)
                logging.info(f"RCM generation completed for document {document_id}, updated: {updated}")
            
            return updated

        except Exception as e:
            import traceback
            error_message = str(e)
            error_traceback = traceback.format_exc()

            logging.error(f"Error processing RCM for document {document_id}: {error_message}")
            logging.error(f"Traceback: {error_traceback}")
            print(f"ERROR: RCM generation failed for document {document_id}: {error_message}", flush=True)
            print(f"Traceback: {error_traceback}", flush=True)

            # Update status to failed in docmeta with error details
            try:
                statedb_manager.update_docmeta(
                    doc_id=str(meta["id"]),
                    meta={
                        "status": "failed",
                        "error_message": error_message,
                        "error_type": type(e).__name__
                    },
                    regulator=regulators
                )
            except Exception as update_error:
                logging.error(f"Failed to update docmeta status to 'failed' for document {document_id}: {update_error}")

            # Update upload status to failed with error details
            if task_id:
                try:
                    error_metadata = meta.copy() if meta else {}
                    error_metadata.update({
                        "error_message": error_message,
                        "error_type": type(e).__name__,
                        "id": document_id
                    })
                    self.text_db.update_upload_status(task_id, "failed", error_metadata)
                except Exception as upload_error:
                    logging.error(f"Failed to update upload status to 'failed' for task {task_id}: {upload_error}")

            # Don't raise the exception - just return None to allow the thread to complete gracefully
            return None

    # ------------------------------------------------------------------------------------
    # Background batch RCM processor for multiple documents
    # ------------------------------------------------------------------------------------
    def process_batch_rcm(self, metadatas, batch_id, task_id, document_type, statedb_manager,
                          regulators, regulator_list, cfg, prompts, generator, rcm_title, user_name):
        """
        Process multiple documents for RCM generation in batch.

        Args:
            metadatas: List of document metadata objects
            batch_id: Unique identifier for this batch
            task_id: Task ID for tracking completion status
            document_type: Type of documents being processed
            statedb_manager: State database manager
            regulators: Regulator filter (sanitized string)
            regulator_list: Original list of regulators (for batch_utils)
            cfg: Configuration object
            prompts: Prompts configuration
            generator: LLM generator
            rcm_title: Custom title for the combined RCM
            user_name: User name extracted from session (passed to avoid request context issues)
        """
        try:
            logging.info(f"Starting batch RCM processing for batch_id: {batch_id}, task_id: {task_id}")
            total_docs = len(metadatas)

            # Generate rcm_creation_date once for the entire batch
            ist_timezone = pytz.timezone('Asia/Kolkata')
            current_time_ist = datetime.now(ist_timezone)
            rcm_creation_date = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')
            
            # FIX: Update docupload status to "rcm_processing" at the START
        
            batch_metadata = {
                "batch_id": batch_id,
                "document_count": total_docs,
                "rcm_title": rcm_title,
                "processing_type": "rcm",  # For check_status enhancement
                "rcm_name": rcm_title or "Batch RCM",  # For check_status enhancement
                "status": "rcm_processing",
                "document_ids": [m["meta"]["id"] for m in metadatas]
            }
            
            # *** NEW: Update docupload table ***
            # This ensures check_status API returns correct status during processing
            self.text_db.update_upload_status(task_id, "rcm_processing", batch_metadata)
            logging.info(f"Updated docupload status to 'rcm_processing' for batch task_id: {task_id}")

            # STEP 1: Set batch_id, upload_type='user_batch' and status for ALL documents
            logging.info(f"Setting batch_id, upload_type='user_batch' and processing status for all {total_docs} documents")

            # STEP 1: Set batch_id, upload_type='user_batch' and rcm_status='processing' for ALL documents FIRST
            # This ensures all documents are visible in browse with processing status from the start
            logging.info(f"Setting batch_id, upload_type='user_batch' and processing status for all {total_docs} documents")
            for meta_item in metadatas:
                meta = meta_item["meta"]
                document_id = meta["id"]

                # Check if RCM already exists
                existing_rcm = meta.get("risk_control_matrix")
                if existing_rcm not in (None, "", []):
                    logging.info(f"Document {document_id} already has RCM, setting batch_id and upload_type")
                    # For docs that already have RCM, append batch_id with metadata using batch_utils
                    try:
                        self.append_batch_id_with_metadata(
                            doc_id=document_id,
                            new_batch_id=batch_id,
                            regulator=regulator_list[0] if regulator_list else "rbi",
                            timestamp=rcm_creation_date,
                            rcm_name=rcm_title
                        )

                        # Also update upload_type
                        statedb_manager.update_docmeta(
                            doc_id=document_id,
                            meta={"upload_type": "user_batch"},
                            regulator=regulators
                        )
                    except Exception as e:
                        logging.error(f"Error updating batch metadata for {document_id}: {e}")
                else:
                    # For docs that need RCM generation, append batch_id with metadata using batch_utils
                    logging.info(f"Setting status to 'rcm_processing' for document {document_id}")

                    try:
                        self.append_batch_id_with_metadata(
                            doc_id=document_id,
                            new_batch_id=batch_id,
                            regulator=regulator_list[0] if regulator_list else "rbi",
                            timestamp=rcm_creation_date,
                            rcm_name=rcm_title
                        )

                        # Also update status and upload_type
                        statedb_manager.update_docmeta(
                            doc_id=document_id,
                            meta={
                                "status": "rcm_processing",
                                "upload_type": "user_batch"
                            },
                            regulator=regulators
                        )
                    except Exception as e:
                        logging.error(f"Error updating batch metadata for {document_id}: {e}")

            logging.info("All documents marked with batch_id, upload_type='user_batch' and processing status. Starting RCM generation...")

            # STEP 2: Now process each document that needs RCM generation
            for idx, meta_item in enumerate(metadatas):
                meta = meta_item["meta"]
                document_id = meta["id"]

                # Check if RCM already exists
                existing_rcm = meta.get("risk_control_matrix")
                if existing_rcm not in (None, "", []):
                    logging.info(f"Document {document_id} already has RCM, skipping generation")
                    # Still track completion for skipped documents
                    self._track_batch_completion(task_id, total_docs, meta)
                    continue

                # Generate RCM for this document
                logging.info(f"Generating RCM for document {document_id}")

                metadata_obj = create_metadata(id=document_id, user_name=user_name, text_db=self.text_db)

                file_text = statedb_manager.get_file_text(doc_id=document_id)

                rcm_handler = rcm_processor_handler(
                    document_type=document_type,
                    generator=generator,
                    content=file_text,
                    config=cfg,
                    prompts=prompts,
                    statedb_manager=statedb_manager,
                    metadata=metadata_obj
                )

                rcm = rcm_handler.generate_rcm(
                    document_type=document_type,
                    doc_id=document_id,
                    statedb_manager=statedb_manager
                )

                # Set upload_type to user_batch for all documents in this batch
                rcm["upload_type"] = "user_batch"

                # Mark status as completed (clear rcm_processing)
                rcm["status"] = "completed"

                # First update the RCM content (WITHOUT rcm_name and rcm_creation_date)
                # Those will be handled by append_batch_id_with_metadata to maintain parallel arrays
                updated = statedb_manager.update_docmeta(
                    doc_id=document_id,
                    meta=rcm,
                    regulator=regulators
                )

                # Then append batch_id with metadata using batch_utils (maintains parallel arrays)
                try:
                    self.append_batch_id_with_metadata(
                        doc_id=document_id,
                        new_batch_id=batch_id,
                        regulator=regulator_list[0] if regulator_list else "rbi",
                        timestamp=rcm_creation_date,
                        rcm_name=rcm_title
                    )
                except Exception as e:
                    logging.error(f"Error appending batch_id with metadata for {document_id}: {e}")

                logging.info(f"RCM generation completed for document {document_id}, updated: {updated}")

                # Track batch completion
                self._track_batch_completion(task_id, total_docs, meta)

            logging.info(f"Batch RCM processing completed for batch_id: {batch_id}")

        except Exception as e:
            logging.error(f"Error in batch RCM processing for batch_id {batch_id}: {e}")
            if task_id:
                try:
                    error_metadata = batch_metadata.copy() if 'batch_metadata' in locals() else {}
                    error_metadata.update({
                        "error_message": str(e),
                        "error_type": type(e).__name__,
                        "processing_type": "rcm",
                        "rcm_name": rcm_title or "Batch RCM"
                    })
                    self.text_db.update_upload_status(task_id, "failed", error_metadata)
                    logging.info(f"Updated docupload status to 'failed' for batch task_id: {task_id}")
                except Exception as update_error:
                    logging.error(f"Failed to update upload status to 'failed' for task {task_id}: {update_error}")
            raise

    # ------------------------------------------------------------------------------------
    # Batch completion tracking method
    # ------------------------------------------------------------------------------------
    def _track_batch_completion(self, task_id, total_docs, metadata):
        """
        Thread-safe method to track batch processing completion.
        Only updates upload status to 'completed' when ALL documents in the batch are done.

        Args:
            task_id: The shared task ID for the batch
            total_docs: Total number of documents in the batch
            metadata: Metadata of the current document
        """
        with self.batch_tracking_lock:
            # Initialize tracking for this task_id if not exists
            if task_id not in self.batch_tracking:
                # Get the initial batch_info from the upload entry
                status_info = self.text_db.check_upload_status(task_id)
                if status_info and len(status_info) > 0:
                    batch_metadata = status_info[0]['meta']
                else:
                    batch_metadata = metadata

                self.batch_tracking[task_id] = {
                    'total': total_docs,
                    'completed': 0,
                    'metadata': batch_metadata
                }

            # Increment completed count
            self.batch_tracking[task_id]['completed'] += 1

            completed = self.batch_tracking[task_id]['completed']
            total = self.batch_tracking[task_id]['total']

            logging.info(f"Batch progress for task {task_id}: {completed}/{total} documents completed")

            # Check if ALL documents are processed
            if completed >= total:
                logging.info(f"All {total} documents in batch {task_id} are processed. Updating status to 'completed'.")
                # All documents done - update status to completed
                self.text_db.update_upload_status(task_id, "completed", self.batch_tracking[task_id]['metadata'])

                # Clean up tracking data
                del self.batch_tracking[task_id]
            else:
                logging.info(f"Batch {task_id} still processing: {completed}/{total} documents done. Not updating status yet.")

    # ------------------------------------------------------------------------------------
    # Helper method to concatenate multiple RCMs from a batch
    # ------------------------------------------------------------------------------------
    def _concatenate_batch_rcms(self, batch_rcms, batch_doc_ids):
        """
        Concatenates multiple RCMs from different documents in a batch into a single RCM.

        Args:
            batch_rcms: List of RCM dictionaries from different documents
            batch_doc_ids: List of document IDs corresponding to each RCM

        Returns:
            Combined RCM dictionary with all processes from all documents
        """
        if not batch_rcms:
            return {}

        # Start with the first RCM as the base
        combined_rcm = {
            "processes": [],
            "document_type": batch_rcms[0].get("document_type", "SOP"),
            "analysis_method": batch_rcms[0].get("analysis_method", "Batch Processing"),
            "processing_stats": {
                "total_documents": len(batch_rcms),
                "batch_processing": True
            }
        }

        # Concatenate all processes from all RCMs
        for idx, rcm in enumerate(batch_rcms):
            doc_id = batch_doc_ids[idx] if idx < len(batch_doc_ids) else f"doc_{idx}"
            processes = rcm.get("processes", [])

            # Add document identifier to each process
            for process in processes:
                process["source_document_id"] = doc_id
                process["source_document_index"] = idx + 1
                combined_rcm["processes"].append(process)

        # Update processing stats
        if "processing_stats" not in combined_rcm:
            combined_rcm["processing_stats"] = {}

        combined_rcm["processing_stats"]["total_processes"] = len(combined_rcm["processes"])
        combined_rcm["processing_stats"]["documents_processed"] = batch_doc_ids

        print(f"Concatenated {len(batch_rcms)} RCMs with total {len(combined_rcm['processes'])} processes", flush=True)

        return combined_rcm

    # ------------------------------------------------------------------------------------
    # Final JSON Response Formatter (Corrected and Verified)
    # ------------------------------------------------------------------------------------
    def response_jsonify_rcm(self, data):
        # Handle both single document and batch formats
        if len(data) == 7:
            # Format with regulator: (rcm_data, title, pdf_path, timestamp, doc_id, batch_doc_ids, regulator)
            rcm_data, title, pdf_path, timestamp, doc_id, batch_doc_ids, regulator = data
            is_batch = batch_doc_ids is not None
        elif len(data) == 6:
            # Batch format: (rcm_data, title, pdf_path, timestamp, doc_id, batch_doc_ids)
            rcm_data, title, pdf_path, timestamp, doc_id, batch_doc_ids = data
            regulator = ""
            is_batch = True
        else:
            # Single document format: (rcm_data, title, pdf_path, timestamp, doc_id)
            rcm_data, title, pdf_path, timestamp, doc_id = data
            batch_doc_ids = None
            regulator = ""
            is_batch = False

        required_output = {
            "processes": [],
            "document_type": rcm_data.get("document_type", "SOP"),
            "analysis_method": rcm_data.get("analysis_method", ""),
            "total_processes": len(rcm_data.get("processes", [])),
            "total_risks": len(rcm_data.get("processes", [])),
            "total_controls": len(rcm_data.get("processes", [])),
            "processing_stats": rcm_data.get("processing_stats", {}),
            "is_batch": is_batch,
        }

        # Add batch information if present
        if is_batch and batch_doc_ids:
            required_output["batch_document_ids"] = batch_doc_ids
            required_output["batch_document_count"] = len(batch_doc_ids)

        for proc in rcm_data.get("processes", []):

            checklist = proc.get("checklist", [])
            first_check = checklist[0] if checklist else {}

            process_entry = {
                "process_name": proc.get("process_name", ""),
                "subprocess_name": proc.get("subprocess_name", ""),
                "risk_description": proc.get("risk_description", ""),
                "risk_type": proc.get("risk_type", ""),

                # Controls
                "control_description": proc.get("control_description", ""),
                "control_nature": proc.get("control_nature", ""),
                "control_type": proc.get("control_type", ""),
                "control_weightage": proc.get("control_weightage", ""),
                "control_design_score": proc.get("control_design_score", ""),
                "control_effectiveness_score": proc.get("control_effectiveness_score", ""),
                "control_risk_score": proc.get("control_risk_score", ""),
                "control_risk_percentage": proc.get("control_risk_percentage", ""),
                "control_risk_rating": proc.get("control_risk_rating", ""),

                # Risk scoring
                "likelihood_of_occurrence_score": proc.get("likelihood_of_occurrence_score", ""),
                "impact_of_occurrence_score": proc.get("impact_of_occurrence_score", ""),
                "inherent_risk_score": proc.get("inherent_risk_score", ""),
                "inherent_risk_rating": proc.get("inherent_risk_rating", ""),
                "residual_risk_score": proc.get("residual_risk_score", ""),
                "residual_risk_rating": proc.get("residual_risk_rating", ""),

                # Additional metadata
                "process_description": proc.get("process_description", ""),
                "applications_used": proc.get("applications_used", ""),
                "control_effective_date": proc.get("control_effective_date", ""),
                "control_owner": proc.get("control_owner", ""),
                "frequency": proc.get("frequency", ""),
                "financial_statement_assertions": proc.get("financial_statement_assertions", []),
                "sample_size": proc.get("sample_size", ""),
                "tod": proc.get("tod", ""),
                "da_performed": proc.get("da_performed", ""),
                "da_scenario": proc.get("da_scenario", ""),
                "additional_da_identification": proc.get("additional_da_identification", []),
                "source_of_da": proc.get("source_of_da", ""),

                "source_page": proc.get("page_number", 1),
                "checklist": proc.get("checklist", []),

                "short_title": first_check.get("short_title", ""),
                "steps": first_check.get("steps", []),
                "action_item": first_check.get("action_item", ""),
            }

            # Add batch-specific fields if this is from a batch
            if is_batch:
                process_entry["source_document_id"] = proc.get("source_document_id", "")
                process_entry["source_document_index"] = proc.get("source_document_index", 0)

            required_output["processes"].append(process_entry)

        return jsonify({
            "content_type": "DzRCMUiComponent",
            "content": {
                "title": title,
                "pdf_path": pdf_path,
                "rcm": required_output,
                "checklist_date": timestamp,
                "document_id": doc_id,
                "regulator":regulator
            },
        })

    # ------------------------------------------------------------------------------------
    def __init__(self, rule: str, methods: list, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.audit = kwargs["audit"]
        self.text_db = kwargs["text_db"]
        self.batch_tracking = {}
        self.batch_tracking_lock = Lock()
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
