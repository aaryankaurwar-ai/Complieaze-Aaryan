"""module for action command functionality."""

from datetime import datetime
from typing import Mapping, Optional, Sequence
import re
import uuid
from threading import Thread
from src.backend.core.command import DZCommand
from flask import jsonify, request
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.create_metadata import create_metadata
from src.backend.utils.metadata_fetcher import MetadataFetcher
from src.backend.utils.tracer import trace
from src.backend.utils.get_regulators import get_regulators
from src.backend.utils.db_ingestion_status import handle_textdb_failure
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
import copy
logger = logger.bind(phase="application")

class Action(DZCommand):
    """Represent an action command class.

    This class inherits from DZCommand and provides
        functionality to retrieve and process metadata
    information based on a provided circular number.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the action command.
        response_jsonify: Formats the response data into a JSON format.

    """
    base_query = "SELECT d.meta FROM docmeta d WHERE (d.meta->>'{field}' = '{value}'"

    def sanitize_input(self, value: str) -> str:
        """Sanitize user input to prevent SQL injection."""
        # Escape single quotes and other potentially dangerous characters
        return re.sub(r"(['\"\\])", r"\\\1", value)

    def build_query(self, field: str, value: str) -> str:
        """Build SQL query with sanitized input."""
        sanitized_value = self.sanitize_input(value)
        return self.base_query.format(field=field, value=sanitized_value)

    def convert_date_format(self, date_str):
        """Convert date string to standard format."""
        if date_str is None:
            return None
        try:
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            return date_obj.strftime("%d-%m-%Y")
        except Exception:
            return date_str

    def clean_checklist(self, checklist_data):
        """
        Clean checklist by removing entries where action_item is empty
        
        Args:
            checklist_data: The checklist data structure containing chapters and checklist items
            
        Returns:
            Cleaned checklist with empty action_item entries removed
        """

        # Create cleaned checklist more efficiently without deep copy
        cleaned_checklist = []

        # Iterate through each chapter in the checklist
        for chapter in checklist_data:
            if 'checklist' in chapter and isinstance(chapter['checklist'], list):
                # Filter out items where action_item is empty list
                filtered_checklist = [
                    item for item in chapter['checklist']
                    if not (isinstance(item.get('action_item'), list) and len(item.get('action_item', [])) == 0)
                ]
                # Only add chapter if it has valid checklist items
                if filtered_checklist:
                    cleaned_chapter = chapter.copy()
                    cleaned_chapter['checklist'] = filtered_checklist
                    cleaned_checklist.append(cleaned_chapter)
            else:
                # Keep chapters without checklist as-is
                cleaned_checklist.append(chapter.copy())

        return cleaned_checklist

    @access_required()
    @trace
    def run(self: "Action", context_document: Optional[str] = None, context_date: Optional[str] = None, **kwargs:Mapping) -> jsonify:
        """Execute the action command.

        Retrieves the circular number and metadata
            dataframe from the session and keyword arguments.
        Filters the metadata dataframe based on the,
            circular number and extracts relevant information.
        If certain information is missing, it replaces it with default messages.
        Returns the formatted response.

        Args:
        ----
            **kwargs (mapping): Keyword arguments
            containing session and metadata dataframe.

        Returns:
        -------
            JSON response: A JSON formatted response containing action,
            previous deadline, and new deadline information.

        """
        try:
            session = kwargs["session"]
            regulators = get_regulators(session, cfg=kwargs["cfg"])
            self.text_db = kwargs["text_db"]
            cfg = kwargs["cfg"]
            domain = cfg["DOMAIN"]
            statedb_manager = kwargs.get("statedb_manager", None)
            prompt_processor = kwargs.get("prompt_processor", None)
            fetcher = MetadataFetcher(self.text_db)

            # Check if doc_id is provided directly from kwargs or request
            document_id_from_request = kwargs.get("doc_id")
            if not document_id_from_request:
                try:
                    document_id_from_request = request.json.get("doc_id")
                except Exception:
                    logger.debug("No doc_id in request")

            metadatas = []
            circular_number = None

            # If doc_id is provided, fetch document directly by ID
            if document_id_from_request:
                logger.info(f"Action command - Document ID provided: {document_id_from_request}")
                query_by_id = f"SELECT meta FROM docmeta WHERE meta->>'id' = '{self.sanitize_input(document_id_from_request)}' AND regulator IN ('{regulators}');"
                metadatas = self.text_db.execute_query(query_by_id)

                if len(metadatas) < 1:
                    # Try to get circular_number for user-friendly error message
                    circular_number_for_error = None
                    user_input = kwargs.get("user_input", None)
                    if user_input and len(user_input) > 1:
                        circular_number_for_error = " ".join(user_input[1:])
                    elif context_document:
                        circular_number_for_error = context_document
                    else:
                        try:
                            circular_number_for_error = request.json.get("context_document")
                        except Exception:
                            logger.debug("No context_document in request")

                    error_message = f"No document found for {circular_number_for_error}" if circular_number_for_error else "No document found"
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": error_message,
                            },
                        },
                    )
            else:
                # Fallback to circular_number search using MetadataFetcher
                circular_number = fetcher.extract_circular_number(
                    session,
                    kwargs.get("user_input"),
                    context_document
                )

                # Run the unified metadata fetcher
                metadatas = fetcher.fetch_metadata(circular_number, context_date, regulators)

            # Check if we have any results after all queries
            if len(metadatas) < 1:
                error_msg = f"No document found for circular number: {circular_number}" if circular_number else "No document found"
                return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": error_msg,
                        },
                    },
                )

            # Handle latest_version redirect
            latest_version = metadatas[0]["meta"].get("latest_version", None)
            if latest_version:
                query5 = self.build_query('id', latest_version) + ");"
                version_result = self.text_db.execute_query(query5)
                if version_result:
                    metadatas = version_result

            checklist = metadatas[0]["meta"].get("auditor_checklist", None)
            document_id = metadatas[0]["meta"]["id"]
            
            if checklist is not None and checklist != "" and checklist != []:
                
                title = metadatas[0]["meta"]["subject"]
                limit_allowed,jsonfied_response = self.audit.audit_access({"document_id":document_id,"subject":title},use_function_name_as_class_name=False)
                if not limit_allowed:
                    return jsonfied_response
                checklist_creation_date = metadatas[0]["meta"].get("checklist_timestamp","No Date")
                pdf_path = f"{domain}/pdf/{document_id!s}"

                cleaned_checklist = self.clean_checklist(checklist)

                # Check if checklist is empty after cleaning
                if not cleaned_checklist or all(not chapter.get('checklist', []) for chapter in cleaned_checklist):
                    # Clean up before returning
                    del metadatas, checklist, cleaned_checklist
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": "No checklist items found for this document.",
                            },
                        },
                    )

                # Prepare response and clean up large objects
                response = self.response_jsonify((cleaned_checklist, title, pdf_path, checklist_creation_date, document_id))

                # Clean up large objects after response is prepared
                del metadatas, checklist, cleaned_checklist

                return response
            
            else:
                # --- If checklist is missing: generate it now ---
                title = metadatas[0]["meta"].get("subject", "Unknown Document")
                limit_allowed, jsonfied_response = self.audit.audit_access({"document_id": document_id, "subject": title}, use_function_name_as_class_name=False)
                if not limit_allowed:
                    return jsonfied_response

                logger.info("Checklist is empty, starting generation process.")
                task_id = str(uuid.uuid4())
                logger.info(f"Generated task ID: {task_id}")

                response = jsonify({
                    "message": "Checklist generation started. You will be notified when the processing is complete.",
                    "taskID": task_id
                })

                # Create task entry with process_doc_type to track it's checklist processing
                self.text_db.create_upload_entry(task_id, "accepted", {
                    "id": document_id,
                    "process_doc_type": "checklist",
                    "subject": title
                })

                user_name = session.get("user_name", "Unknown User")

                metadata = create_metadata(id=document_id, user_name=user_name, text_db=self.text_db)

                Thread(target=self.process_checklist, kwargs={
                    "metadata": metadata,
                    "statedb_manager": statedb_manager,
                    "prompt_processor": prompt_processor,
                    "regulators": regulators,
                    "task_id": task_id
                }).start()

                return response, 202
        
        except Exception as e:            
            logger.error(f"Exception in action command: {e}", exc_info=True)

            # Properly clean up large variables in exception path
            # Check and clean up only if variables exist
            try:
                if 'metadatas' in dir():
                    del metadatas  # noqa: F821
            except:
                pass
            try:
                if 'checklist' in dir():
                    del checklist  # noqa: F821
            except:
                pass
            try:
                if 'cleaned_checklist' in dir():
                    del cleaned_checklist  # noqa: F821
            except:
                pass

            try:
                session = kwargs["session"]
                cfg = kwargs["cfg"]
                regulators = get_regulators(session,cfg)
                public_regulators = cfg.get("PUBLIC_REGULATORS")
                # Split regulators string by "', '" to get list of regulator names
                regulators_list = regulators.split("', '")
                if any(r.lower() in [p.lower() for p in public_regulators] for r in regulators_list):
                    print("✅ Public regulator detected in exception handler, calling handle_textdb_failure.", flush=True)
                    return handle_textdb_failure(kwargs)
            except Exception as fallback_error:
                logger.error(f"[checklist] Error in fallback handling: {fallback_error}")
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Unable to retrieve checklist at this time. Please try again later."},
                        },
                        )
            
    def process_checklist(self, metadata, statedb_manager, prompt_processor, regulators, task_id=None):
        """
        Process checklist generation in background thread.

        Args:
            metadata: Document metadata
            statedb_manager: State database manager instance
            prompt_processor: Prompt processor instance
            regulators: Regulators string
            task_id: Optional task ID for tracking upload status
        """
        try:
            logger.info(f"Starting checklist generation for document {metadata['id']}")

            # Update status to checklist_processing before starting checklist generation
            statedb_manager.update_docmeta(
                doc_id=str(metadata["id"]),
                meta={"status": "checklist_processing"},
                regulator=regulators
            )

            file_text = statedb_manager.get_file_text(doc_id=metadata["id"])

            # Call generate_checklist
            checklist_output = prompt_processor.generate_checklist(
                file_text=file_text,
                metadata=metadata,
                prompt_name="create_checklist_prompt"
            )

            logger.debug(f"Generated checklist type: {type(checklist_output)}")

            # -------------------------------------------
            # FIX → extract formatted_checklist from tuple
            # -------------------------------------------
            if isinstance(checklist_output, tuple):
                # checklist_output = (formatted_checklist, all_sections)
                formatted_checklist = checklist_output[0]
            else:
                raise Exception(
                    f"generate_checklist() should return a tuple but returned {type(checklist_output)}"
                )

            # Validate extracted checklist
            if not isinstance(formatted_checklist, dict):
                raise Exception(
                    f"Formatted checklist must be a dict but got {type(formatted_checklist)}"
                )

            logger.info("Checklist dict extracted successfully")

            # Mark status as completed after checklist generation
            formatted_checklist["status"] = "completed"

            # Update DB with formatted_checklist only
            updated = statedb_manager.update_docmeta(
                doc_id=str(metadata["id"]),
                meta=formatted_checklist,
                regulator=regulators
            )

            # Update upload status to completed
            # Preserve process_doc_type from original upload entry
            if task_id:
                completion_metadata = metadata.copy()
                completion_metadata["process_doc_type"] = "checklist"
                self.text_db.update_upload_status(task_id, "completed", completion_metadata)

            logger.info(f"Updated document metadata: {updated}")
            return updated

        except Exception as e:
            logger.error(f"Error processing checklist for document {metadata['id']}: {e}", exc_info=True)

            # Update status to failed in docmeta
            try:
                statedb_manager.update_docmeta(
                    doc_id=str(metadata["id"]),
                    meta={"status": "failed"},
                    regulator=regulators
                )
            except Exception as update_error:
                logger.error(f"Failed to update docmeta status to 'failed' for document {metadata['id']}: {update_error}")

            # Update upload status to failed
            if task_id:
                try:
                    self.text_db.update_upload_status(task_id, "failed", metadata)
                except Exception as upload_error:
                    logger.error(f"Failed to update upload status to 'failed' for task {task_id}: {upload_error}")

            raise

    def convert_to_html(self, checklist_json):
        if isinstance(checklist_json, list):
            chapter_dict = {}

            # Iterate through the checklist_json and store chapters with the longest checklist
            for chapter in checklist_json:
                if chapter["checklist"]:  # Check if the checklist is not empty
                    chapter_name = chapter["chapter_name"]
                    if chapter_name not in chapter_dict or len(chapter["checklist"]) > len(chapter_dict[chapter_name]["checklist"]):
                        chapter_dict[chapter_name] = chapter

            # Generate HTML content
            html_content = "<html><head><style>"
            html_content += "body { font-family: Arial, sans-serif; }"
            html_content += ".chapter { margin-top: 20px; }"
            html_content += ".chapter h2 { color: #2e6c80; text-align: center; }"
            html_content += ".chapter ul { margin: 0; padding: 0; list-style-type: none; }"
            html_content += ".chapter li { margin: 5px 0; line-height: 1.5;}"
            html_content += "</style></head><body>"
            all_empty = all(not chapter["checklist"] for chapter in chapter_dict.values())

            if all_empty:
                # Display message if no checklists are available in any chapter
                html_content += "<h3>No checklist items generated</h3>"
            else:
                for chapter_name, chapter in chapter_dict.items():
                    html_content += '<div class="chapter">'
                    html_content += f"<h2>{chapter_name.upper()}</h2><ul>"

                    for item in chapter["checklist"]:
                        short_title = item["short_title"]
                        action_item = item["action_item"]
                        html_content += f"<li><strong>{short_title}</strong>: {action_item}</li>"  # <input type="checkbox">

                    html_content += "</ul></div>"

            html_content += "</body></html>"

            return html_content
        else:
            action = checklist_json[0]
            deadline = checklist_json[2]
            circu_num = checklist_json[4]
            html_content = "<html><head><style>"
            html_content += "body { font-family: Arial, sans-serif; }"
            html_content += ".chapter { margin-top: 20px; }"
            html_content += ".chapter h2 { color: #2e6c80; text-align: center; }"
            html_content += ".chapter ul { margin: 0; padding: 0; list-style-type: none; }"
            html_content += ".chapter li { white-space: pre-wrap; margin: 5px 0; line-height: 1.5;}"
            html_content += "</style></head><body>"
            html_content += '<div class="chapter">'
            html_content += f"<h2>{circu_num}</h2><ul>"
            html_content += f"<li>{action}</li>"
            html_content += f"<li><strong>Deadline:</strong> {deadline}</li>"
            html_content += "</ul></div>"
            html_content += "</body></html>"

            return html_content
        
    def response_jsonify(self,assistant_response):
        """Formats the response data into a JSON format.

        Args:
        ----
            assistant_response (tuple): A tuple containing action,
            previous deadline, and new deadline information.

        Returns:
        -------
            JSON response: A JSON formatted response containing action,
            previous deadline, and new deadline information.

        """
        html_content = self.convert_to_html(assistant_response[0])


        if isinstance(assistant_response[0], list):
            json_output = {"checklist":assistant_response[0],
                        "checklist_date":assistant_response[3]}
        else:
            json_output = None
        doc_id = assistant_response[4]
        check_file_query = f"SELECT meta FROM docmeta where id ='{doc_id}';"
        resp = self.text_db.execute_query(check_file_query)

        try:
            if resp[0].get('meta', {}).get('upload_type', '').lower() in ['rcm', 'excel']:
                upload_type = 'excel'
                result = jsonify({
                    "content_type": "DzAuditorUiComponent",
                    "content":{
                        "asstresponse": html_content,
                        "title": assistant_response[1],
                        "pdf_path": assistant_response[2],
                        'json_output': json_output,
                        'document_id' :assistant_response[4],
                        'upload_type':upload_type

                        },
                    })
                # Clean up before returning
                del html_content, resp, check_file_query
                return result

            result = jsonify({
                "content_type": "DzAuditorUiComponent",
                "content":{
                    "asstresponse": "Rendered in frontend now",
                    "title": assistant_response[1],
                    "pdf_path": assistant_response[2],
                    'json_output': json_output,
                    'document_id' :assistant_response[4]

                    },
                })
            # Clean up before returning
            del html_content, resp, check_file_query
            return result

        except Exception as e:
            logger.error(f"An error occurred while preparing the response JSON: {e}", exc_info=True)
            # Clean up on exception - only delete if they exist
            try:
                if 'html_content' in dir():
                    del html_content  # noqa: F821
            except:
                pass
            try:
                if 'resp' in dir():
                    del resp  # noqa: F821
            except:
                pass
            try:
                if 'check_file_query' in dir():
                    del check_file_query  # noqa: F821
            except:
                pass
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Unable to retrieve checklist at this time. Please try again later."},
                        },
                        )

    def __init__(self: "Action", rule: str,
                 methods: list,
                 *args:Sequence,
                 **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        PParameters
        ----------
        rule (str): The endpoint rule.
        methods (list): The allowed HTTP methods.
        *args: Variable length argument list.
        **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        super().__init__( *args, **kwargs)
        self.audit = kwargs["audit"]
        self.text_db = kwargs["text_db"]
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)


