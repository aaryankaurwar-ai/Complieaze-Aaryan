"""Module for Chat Bot functionality."""

from datetime import datetime
import os
from flask import jsonify, request
import json
from threading import Thread, Lock
import uuid
import pytz
import random
import hashlib
import xxhash
import subprocess
from pathlib import Path
import logging
import fitz  # PyMuPDF
from src.backend.non_functional_block.rbac.access_required import api_access_required
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.document_uploader.auditor_document_handler import AuditorDocumentHandler
from src.backend.non_functional_block.data_pipeline.core.handler import (
    get_file_processor_handler
)
from src.backend.core.handler import get_billing_decorator

def normalize_batch_id_to_list(batch_id):
    """Normalizes batch_id field to a list regardless of its stored format."""
    if batch_id is None:
        return []
    if isinstance(batch_id, list):
        return batch_id
    return [batch_id]


class DocumentUploaderWrapper:
    """
    Wrapper class for DocumentUploader to handle file uploads.
    """

    def __init__(self,app,statedb_manager,text_db,command,session,connector,upload_cfg,data_loader,cfg,audit,prompt_processor,license_manager,generator):
        """
        Initialize the DocumentUploaderWrapper with a DocumentUploader instance.

        :param document_uploader: An instance of DocumentUploader.
        """
        self.app = app
        self.text_db = text_db
        self.commands = command
        self.session = session
        self.connector = connector
        self.upload_cfg = upload_cfg
        self.data_loader = data_loader
        self.statedb_manager=statedb_manager
        self.cfg = cfg
        self.audit = audit
        self.generator = generator
        self.processor = get_file_processor_handler(file_type='pdf', chunk_size=self.upload_cfg['CHUNK_SIZE'], chunk_overlap=self.upload_cfg['CHUNK_OVERLAP'], connector=self.connector)

        self.logger = logging.getLogger(__name__)
        self.prompt_processor = prompt_processor
        self.license_manager=license_manager
        self.document_handler = AuditorDocumentHandler(text_db, command, upload_cfg,cfg)
        self.billing_guard = get_billing_decorator(self.cfg)
        # Track per-task progress for multi-file uploads so status does not flip to
        # "completed" before all file threads finish.
        self.upload_task_tracking = {}
        self.upload_task_tracking_lock = Lock()
        self.register_routes()
        
    def register_routes(self):
        """
        Registers all the API endpoints associated with document upload.
        """
        self.app.route("/upload_doc/upload_file_type", methods=["POST"])(self.upload_file_type)
        self.app.route("/upload_doc", methods=["POST","GET"])(self.upload_docs)
        # self.app.route("/upload_doc", methods=["POST","GET"])(
        #     api_access_required()(
        #         self.license_manager.license_validator(
        #             self.billing_guard(
        #                 self.upload_docs
        #             )
        #         )
        #     )
        # )

  
        self.app.route("/check_status")(self.check_status)
        
    def _get_file_type(self, mimetype):
        """
        Maps MIME type to supported file types.

        Parameters
        ----------
        mimetype : str
            MIME type of the uploaded file.

        Returns
        -------
        str or None
            'pdf', 'excel' or None if unsupported.
        """
        allowed_types = {
            'application/pdf': 'pdf',
            'application/vnd.ms-excel': 'excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'excel',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'word',
            'application/msword': 'word'
        }
        return allowed_types.get(mimetype)
        
    def upload_file_type(self):
        """
        Endpoint to determine the file type (PDF or Excel) based on MIME type.

        Returns
        -------
        Response
            JSON response with detected file type or error message.
        """
        file = None
        file_mime_type = None
        file_type = None
        try:
            if 'file' not in request.files:
                # Clean up before returning
                del file, file_mime_type, file_type
                return jsonify({'error': 'No file part'}), 400

            file = request.files['file']

            if file.filename == '':
                # Clean up before returning
                del file, file_mime_type, file_type
                return jsonify({'error': 'No selected file'}), 400

            # Get the MIME type from the uploaded file
            file_mime_type = file.mimetype
            file_type = self._get_file_type(file_mime_type)

            if file_type:
                # Clean up before returning success
                del file, file_mime_type
                return jsonify({'file_type': file_type}), 200
            else:
                # Clean up before returning error
                del file, file_mime_type, file_type
                return jsonify({'error': 'Invalid file type'}), 400
        except Exception as e:
            self.logger.exception(f"Error in upload_file_type: {e}")
            # Clean up before returning on error
            if file is not None:
                del file
            if file_mime_type is not None:
                del file_mime_type
            if file_type is not None:
                del file_type
            return jsonify({'error': 'We couldn’t identify the uploaded file type. Please upload a valid PDF or Excel file.'}), 400
        
    def _generate_pdf_id(self, content):
        """
        Generates a SHA256 hash as a unique ID for the PDF.

        Parameters
        ----------
        content : bytes
            Binary content of the file.

        Returns
        -------
        str
            SHA256 hash string.
        """
        hash_object = xxhash.xxh64()
        hash_object.update(content)
        hash_digest = hash_object.hexdigest()
        # Clean up hash_object after use
        del hash_object
        return hash_digest
    
    def _normalize_date(self, date):
        """
        Normalizes the date string to a standard format.

        Parameters
        ----------
        date_str : str
            Date string to normalize.

        Returns
        -------
        str
            Normalized date string.
        """
        timezone = None
        current_time_ist = None
        try:
            if len(date)==0:
                timezone = pytz.timezone('Asia/Kolkata')
                current_time_ist = datetime.now(timezone)
                date = current_time_ist.strftime('%d-%m-%Y')
            elif "/" in date:
                date = date.replace("/","-")
            print("setdate:-", date,type(date),len(date), flush=True)
            return date
        except ValueError:
            return None
        finally:
            # Clean up objects only if they were created
            if timezone is not None:
                del timezone
            if current_time_ist is not None:
                del current_time_ist
        
    def _create_error_response(self, message, status=400):
        """
        Creates standardized error response.

        Parameters
        ----------
        message : str
            Error message
        status : int
            HTTP status code (default is 400)

        Returns
        -------
        tuple
            JSON response and status code
        """
        return jsonify({
            "content_type": "DzTextUiComponent",
            "content": {"asstresponse": message},
        }), status
        
    def _validate_file(self, file):
        """
        Validates uploaded file.
        
        Parameters
        ----------
        file : FileStorage
            Uploaded file object
            
        Returns
        -------
        tuple or None
            Error response tuple if validation fails, None if passes
        """
        if not file:
            return self._create_error_response("No file part in the request")
            
        if file.filename == '':
            return self._create_error_response("No file selected for uploading")
            
        if not file.filename.lower().endswith(('.pdf', '.xls', '.xlsx', '.doc', '.docx')):
            return self._create_error_response("Only PDF, EXCEL, WORD files are allowed")

            
        return None
    
    def _prepare_excel_file_info(self, file, custom_regulator_name):
        """
        Feature-specific method for Excel file info preparation.
        
        Parameters
        ----------
        file : FileStorage
            Uploaded file
        custom_regulator_name : str
            Regulator name
            
        Returns
        -------
        dict
            Excel file info
        """
        custom_regulator = None
        prefixed_values = None
        selected_value = None
        file_info = None
        upload_type = None
        try:
            # Extract Excel-specific metadata
            custom_regulator_name = request.form.get("selected Regulator", "")
            custom_regulator = [i.replace(" ", "_").lower() for i in custom_regulator_name.split(",")]
            
            # Feature-specific logic for selecting regulator
            prefixed_values = [item for item in custom_regulator if item != "internal_guidelines" and item.endswith("internal_guidelines")]
            selected_value = random.choice(prefixed_values) if prefixed_values else "internal_guidelines"
            custom_regulator_name = selected_value
            # Clean up temporary lists
            del custom_regulator, prefixed_values, selected_value

            # Set processor for Excel files
            self.statedb_manager.processor = get_file_processor_handler(file_type='excel', connector=self.connector)
            
            # Parse file info
            file_info = request.form.get("file_info")
            print("file_info", file_info, flush=True)
            file_info = json.loads(file_info)
            upload_type = "excel"
            file_info.update({"upload_type": str(upload_type)})
            file_info.update({"header_row_no": int(file_info['header'])-1})
            # Clean up upload_type after use
            del upload_type

            return file_info
        except Exception as e:
            self.logger.error("Bad JSON in file_info: %s", e)
            self.logger.exception(f"Error in _prepare_excel_file_info: {e}")
            # Clean up objects conditionally on error
            if custom_regulator is not None:
                del custom_regulator
            if prefixed_values is not None:
                del prefixed_values
            if selected_value is not None:
                del selected_value
            if upload_type is not None:
                del upload_type
            return None
    
    def _prepare_common_fields(self, result, file_id):
        """
        Extracts common fields from a docmeta result row.

        Parameters
        ----------
        result : dict
            A single row from the docmeta query (contains 'meta' key).
        file_id : str
            Document ID used to build the PDF path.

        Returns
        -------
        tuple
            (subject, pdf_path, checklist_creation_date)
        """
        subject = result["meta"].get("subject")
        regulator = result["regulator"]
        pdf_path = f"{self.cfg['DOMAIN']}pdf/{file_id}"
        checklist_creation_date = result["meta"].get("checklist_timestamp", "No Date")
        return subject, pdf_path, checklist_creation_date, regulator

    def _extract_first_page_text(self, file_content, file_extension):
        """
        Extracts text from the first page of a PDF or Word document.
        """
        
        if file_extension == '.pdf':
            try:
                doc = fitz.open(stream=file_content, filetype="pdf")
                first_page_text = doc[0].get_text() if len(doc) > 0 else ""
                doc.close()
                return first_page_text
            except Exception as e:
                print(f"ERROR: Failed to extract PDF text: {e}", flush=True)
                return ""
                
        elif file_extension in ['.doc', '.docx']:
            import tempfile
            temp_file_path = None
            pdf_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=file_extension, delete=False) as tmp:
                    tmp.write(file_content)
                    temp_file_path = tmp.name
                
                
                out_dir = os.path.dirname(temp_file_path)
                result = subprocess.run(
                    ['libreoffice', '--headless', '--convert-to', 'pdf', '--outdir', out_dir, temp_file_path],
                    check=False, 
                    capture_output=True,
                    timeout=30  # Add timeout
                )
                
                if result.stderr:
                    print(f"DEBUG: LibreOffice stderr: {result.stderr.decode()}", flush=True)
                
                pdf_path = os.path.splitext(temp_file_path)[0] + ".pdf"
                
                if os.path.exists(pdf_path):
                    doc = fitz.open(pdf_path)
                    text = doc[0].get_text() if len(doc) > 0 else ""
                    doc.close()
                    print(f"DEBUG: Extracted Word->PDF text length: {len(text)}", flush=True)
                    return text
                else:
                    print(f"ERROR: PDF not created at {pdf_path}", flush=True)
                    return ""
                    
            except Exception as e:
                print(f"ERROR: Failed to extract Word text: {e}", flush=True)
                import traceback
                print(traceback.format_exc(), flush=True)
                return ""
            finally:
                # Cleanup temp files
                if temp_file_path and os.path.exists(temp_file_path):
                    try:
                        os.unlink(temp_file_path)
                    except:
                        pass
                if pdf_path and os.path.exists(pdf_path):
                    try:
                        os.unlink(pdf_path)
                    except:
                        pass
        
        return ""

    def _extract_title_from_text(self, text: str, filename: str = "") -> str:
        """
        Use LLM to extract the title/subject from the provided text.

        Args:
            text (str): Text extracted from the first page
            filename (str): Original filename for fallback

        Returns:
            str: Extracted title/subject
        """
        try:
            def _fallback_title() -> str:
                if text:
                    for line in text.splitlines():
                        cleaned = line.strip()
                        if len(cleaned) >= 4:
                            return cleaned[:200]
                return os.path.splitext(filename)[0] if filename else "Untitled Document"

            if not text or len(text.strip()) == 0:
                return _fallback_title()
            # Load prompt template from config
            prompt_template = self.cfg["TEMPLATES"]["TITLE_EXTRACTION_PROMPT_TEMPLATE"]

            # Inject document text into prompt
            prompt = prompt_template.format(text=text)
            
            # Use the generator to extract title
            response = self.generator.generate_response(input_text=prompt, feature="CHECKLIST_CREATION")
            print(f"LLM response for title extraction: {response}", flush=True)

            # Extract the title from response
            if isinstance(response, str):
                title = response.strip()
            elif hasattr(response, 'content'):
                title = response.content.strip()
            else:
                title = str(response).strip()

            # Clean up the title
            title = title.replace('\n', ' ').strip()
            
            print(f"Extracted title before validation: '{title}'", flush=True)  

            # # If title is empty or too short, use filename
            # if not title or len(title) < 3:
            #     title = os.path.splitext(filename)[0] if filename else "Untitled Document"

            # Limit title length
            # if len(title) > 200:
            #     title = title[:200]

            # if not title or len(title) < 3:
            #     return _fallback_title()
            # return title[:200]
            return title

        except Exception as e:
            logging.error(f"Error extracting title using LLM: {e}", exc_info=True)
            # return _fallback_title()

    @trace
    # @billing_spike_guard  #uncomment only for saas
    def upload_docs(self):
        """
        Endpoint to handle uploading of one or more PDF, Excel, or Word documents.
        Supports batch uploads (up to 5 files) with shared batch_id.
        Triggers asynchronous processing for new files; returns cached results for duplicates.

        Returns
        -------
        Response
            202 if accepted for processing, 400 if validation fails,
            or 200 if returning an existing checklist/RCM.
        """
        try:
            # self.session = {
            #     "email": "testuser@example.com",
            #     "user_name": "Test User",
            #     "username": "testuser",
            #     "workspace": "default_workspace"
            # }
            subject = request.form.get("subject")
            date = request.form.get("date", "")
            custom_regulator_name = request.form.get("regulator", "")
            custom_regulator_name = custom_regulator_name.replace(" ", "_").lower()
            process_doc_type = request.form.get("process_doc_type", "")
            process_doc_type_l = process_doc_type.lower()
            document_type = request.form.get("doc_type", "sop")
            print("document_type:-", document_type, type(document_type), flush=True)
            print("process_doc_type:-", process_doc_type, type(process_doc_type), flush=True)
            print("presetdate:-", date, type(date), len(date), "custom_regulator_name", custom_regulator_name, flush=True)
            date = self._normalize_date(date)

            # Support multiple files — check for 'files' key first, fall back to 'file'
            files = request.files.getlist('files')
            if not files or len(files) == 0:
                if 'file' not in request.files:
                    return self._create_error_response("No file part in the request")
                files = [request.files['file']]

            # Validate max 5 files
            if len(files) > 5:
                return self._create_error_response("Maximum 5 files allowed per upload")

            # Validate each file
            for file in files:
                if file.filename == '':
                    return self._create_error_response("No file selected for uploading")
                if not file.filename.lower().endswith(('.pdf', '.xls', '.xlsx', '.doc', '.docx')):
                    return self._create_error_response("Only PDF, EXCEL, and WORD files are allowed")

            # Shared batch identifier for all files in this request
            batch_id = str(uuid.uuid4())
            print(f"Generated batch_id: {batch_id} for {len(files)} file(s)", flush=True)

            # --- Per-file preprocessing: hash, extension, Excel info, subject extraction ---
            file_details = []
            for file in files:
                if file.filename.lower().endswith(('.xls', '.xlsx')):
                    custom_regulator_name = request.form.get("selected Regulator", "")
                    custom_regulator = [i.replace(" ", "_").lower() for i in custom_regulator_name.split(",")]
                    prefixed_values = [item for item in custom_regulator if item != "internal_guidelines" and item.endswith("internal_guidelines")]
                    selected_value = random.choice(prefixed_values) if prefixed_values else "internal_guidelines"
                    custom_regulator_name = selected_value
                    self.statedb_manager.processor = get_file_processor_handler(file_type='excel', connector=self.connector)
                    file_info = request.form.get("file_info")
                    file_info = json.loads(file_info)
                    upload_type = "excel"
                    file_info.update({"upload_type": str(upload_type)})
                    file_info.update({"header_row_no": int(file_info['header']) - 1})
                    print("file_info", file_info, flush=True)
                else:
                    file_info = None

                file_content = file.read()
                hash_object = hashlib.sha256()
                hash_object.update(file_content)
                pdf_id = hash_object.hexdigest()
                file_extension = Path(file.filename.lower()).suffix
                file.seek(0)

                # Extract subject per-file for multi-file PDF/Word uploads
                extracted_subject = subject  # default: form-level subject
                is_pdf_or_word = file_extension in ['.pdf', '.doc', '.docx']

                if len(files) > 1 and is_pdf_or_word:
                    print(f"Extracting subject for PDF/Word file: {file.filename}", flush=True)
                    try:
                        first_page_text = self._extract_first_page_text(file_content, file_extension)
                        extracted_subject = self._extract_title_from_text(first_page_text, file.filename)
                        print(f"Extracted subject: {extracted_subject}", flush=True)
                    except Exception as e:
                        print(f"Error extracting subject for {file.filename}: {e}", flush=True)
                        extracted_subject = "No Title Found"
                elif file_extension in ['.xls', '.xlsx']:
                    print(f"Excel file detected: {file.filename}, using form subject", flush=True)

                file_details.append({
                    'file_content': file_content,
                    'pdf_id': pdf_id,
                    'file_extension': file_extension,
                    'file_info': file_info,
                    'filename': file.filename,
                    'subject': extracted_subject
                })

            # --- Check existence for ALL files in the batch ---
            public_regulator_documents = []
            for file_detail in file_details:
                pdf_id_check = file_detail['pdf_id']
                existing_query_check = "SELECT meta, regulator FROM docmeta WHERE id=:pdfid"
                params_check = {'pdfid': pdf_id_check}
                results_check = self.text_db.execute_query(query=existing_query_check, params=params_check)

                if len(results_check) > 0:
                    existing_meta = results_check[0]['meta']
                    existing_regulator = results_check[0].get('regulator', '').lower()
                    file_detail['exists'] = True
                    file_detail['existing_regulator'] = existing_regulator

                    rcm = existing_meta.get('risk_control_matrix')
                    file_detail['has_rcm'] = rcm not in (None, '', [], {})

                    existing_batch_id = existing_meta.get('batch_id')
                    file_detail['existing_batch_ids'] = normalize_batch_id_to_list(existing_batch_id)
                    file_detail['original_upload_type'] = existing_meta.get('upload_type')

                    print(f"Document {pdf_id_check} exists: has_rcm={file_detail['has_rcm']}, upload_type={file_detail['original_upload_type']}, regulator={existing_regulator}", flush=True)
                else:
                    file_detail['exists'] = False
                    file_detail['has_rcm'] = False
                    file_detail['existing_batch_ids'] = []
                    file_detail['original_upload_type'] = None
                    file_detail['existing_regulator'] = None

            # --- Block RCM generation for public regulatory documents ---
            if "rcm" in process_doc_type_l:
                public_regulators = [reg.lower() for reg in self.cfg.get('PUBLIC_REGULATORS', [])]
                print(f"Public regulators list: {public_regulators}", flush=True)

                for file_detail in file_details:
                    if file_detail.get('exists') and file_detail.get('existing_regulator'):
                        existing_reg = file_detail['existing_regulator'].lower()
                        if existing_reg in public_regulators:
                            public_regulator_documents.append({
                                'filename': file_detail['filename'],
                                'regulator': file_detail['existing_regulator'].replace('_', ' ').upper()
                            })
                            print(f"Document {file_detail['filename']} is a public regulatory document from {existing_reg}", flush=True)

                if public_regulator_documents:
                    regulator_name = public_regulator_documents[0]['regulator']
                    full_error_message = (
                        f"It is a regulatory document from {regulator_name}. "
                        "Cannot generate RCM for public regulatory documents. "
                        "RCM generation is only supported for internal documents (SOPs, policies, procedures, etc.)."
                    )
                    return self._create_error_response(full_error_message)

            # --- Use first file as the primary reference for task_id / existing-doc checks ---
            first_file_details = file_details[0]
            pdf_id = first_file_details['pdf_id']
            file_extension = first_file_details['file_extension']
            file_info = first_file_details['file_info']

            task_id = str(uuid.uuid4())
            existing_query = """SELECT * from docmeta where id=:pdfid"""
            params = {'pdfid': pdf_id}
            results = self.text_db.execute_query(query=existing_query, params=params)
            action_command = self.commands.get("action")
            rcm_command = self.commands.get("rcm")
            user_name = self.session["user_name"]
            meta = results[0]["meta"] if len(results) > 0 else {}

            # --- Inner helper: kick off background processing for all files ---
            def start_background_processing(message):
                self.audit.audit_access({"document_id": pdf_id, "subject": subject, "batch_id": batch_id}, use_function_name_as_class_name=True)
                response = jsonify({
                    "message": message,
                    "taskID": task_id,
                    "batch_id": batch_id,
                    "file_count": len(file_details)
                })
                self.text_db.create_upload_entry(task_id, "accepted", {
                    'id': pdf_id,
                    'batch_id': batch_id,
                    'file_count': len(file_details),
                    'process_doc_type': process_doc_type,
                    'subject': subject
                })
                print(f"DEBUG: Created upload entry with process_doc_type={process_doc_type}, subject={subject}, task_id={task_id}", flush=True)

                upload_type = "user_batch" if len(file_details) > 1 else "user_single"

                ist_timezone = pytz.timezone('Asia/Kolkata')
                current_time_ist = datetime.now(ist_timezone)
                rcm_creation_date = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')
                checklist_timestamp = rcm_creation_date

                # Determine initial status based on process_doc_type
                if process_doc_type_l:
                    if "checklist" in process_doc_type_l or "auditor_checklist" in process_doc_type_l:
                        processing_status = "checklist_processing"
                    elif "rcm" in process_doc_type_l:
                        processing_status = "rcm_processing"
                    else:
                        processing_status = "processing"
                else:
                    processing_status = "processing"

                # Create placeholder entries for NEW documents before spawning threads
                print(f"Creating placeholder entries for {len(file_details)} file(s) before starting threads", flush=True)
                for idx, file_detail in enumerate(file_details):
                    file_subject = file_detail.get('subject', subject)
                    file_pdf_id = file_detail['pdf_id']

                    if not file_detail.get('exists', False):
                        placeholder_metadata = {
                            "id": file_pdf_id,
                            "subject": file_subject,
                            "date": date,
                            "regulator_document_type": "upload_doc",
                            "document_uploader": user_name,
                            "checklist_timestamp": checklist_timestamp,
                            "status": processing_status,
                            "rcm_name": subject,
                            "rcm_creation_date": rcm_creation_date,
                            "upload_type": upload_type,
                            "batch_id": [batch_id],
                            "file_index": idx
                        }
                        try:
                            self.text_db.update_upload_status(task_id, processing_status, placeholder_metadata)
                            print(f"Created placeholder entry for document {file_pdf_id} (file {idx+1}/{len(file_details)})", flush=True)
                        except Exception as e:
                            print(f"Error creating placeholder for {file_pdf_id}: {e}", flush=True)
                    else:
                        print(f"Document {file_pdf_id} already exists, skipping placeholder creation", flush=True)

                # Spawn a processing thread for each file
                for idx, file_detail in enumerate(file_details):
                    file_subject = file_detail.get('subject', subject)
                    skip_processing = file_detail.get('exists', False) and file_detail.get('has_rcm', False)

                    process_thread = Thread(target=self.process_document, kwargs={
                        'file_content': file_detail['file_content'],
                        'pdf_id': file_detail['pdf_id'],
                        'subject': file_subject,
                        'date': date,
                        'command': action_command,
                        'task_id': task_id,
                        'user_name': user_name,
                        'custom_regulator_name': custom_regulator_name,
                        'file_info': file_detail['file_info'],
                        'file_extension': file_detail['file_extension'],
                        'document_type': document_type,
                        'process_doc_type': process_doc_type,
                        'batch_id': batch_id,
                        'file_index': idx + 1,
                        'total_files': len(file_details),
                        'rcm_name': subject,
                        'rcm_creation_date': rcm_creation_date,
                        'skip_full_processing': skip_processing,
                        'existing_batch_ids': file_detail.get('existing_batch_ids', []),
                        'original_upload_type': file_detail.get('original_upload_type'),
                        'upload_type': upload_type
                    })
                    process_thread.start()
                return response, 202

            # --- Route based on process_doc_type ---
            if "checklist" in process_doc_type_l or "auditor_checklist" in process_doc_type_l:
                auditors_checklist = meta.get("auditor_checklist")
                print("auditor checklist:", auditors_checklist, flush=True)
                if len(results) > 0 and auditors_checklist:
                    subject_val, pdf_path, checklist_creation_date, regulator = self._prepare_common_fields(results[0], pdf_id)
                    res = action_command.response_jsonify((auditors_checklist, subject_val, pdf_path, checklist_creation_date, pdf_id, regulator))

                    existing_regulator = first_file_details.get('existing_regulator', '')
                    if existing_regulator:
                        response_json = res.get_json()
                        if response_json and 'content' in response_json:
                            response_json['content']['existing_regulator'] = existing_regulator.replace('_', ' ').upper()
                            res = jsonify(response_json)

                    self.audit.audit_access({"document_id": pdf_id, "subject": subject_val}, use_function_name_as_class_name=True)
                    return res, 200
                else:
                    return start_background_processing("Auditor checklist generation started. You will be notified when the processing is complete.")

            elif "rcm" in process_doc_type_l:
                rcm = meta.get("risk_control_matrix")
                print("rcm:", rcm, flush=True)
                # Single file with existing RCM → return immediately
                # Batch or missing RCM → background processing
                if len(file_details) == 1 and len(results) > 0 and rcm:
                    print("inside rcm if - single file with existing RCM", flush=True)
                    subject_val, pdf_path, date_val, regulator = self._prepare_common_fields(results[0], pdf_id)
                    print("date:", date_val, flush=True)
                    res = rcm_command.response_jsonify_rcm((rcm, subject_val, pdf_path, date_val, pdf_id, None, regulator))

                    existing_regulator = first_file_details.get('existing_regulator', '')
                    if existing_regulator:
                        response_json = res.get_json()
                        if response_json and 'content' in response_json:
                            response_json['content']['existing_regulator'] = existing_regulator.replace('_', ' ').upper()
                            res = jsonify(response_json)

                    self.audit.audit_access({"document_id": pdf_id, "subject": subject_val}, use_function_name_as_class_name=True)
                    return res, 200
                else:
                    print(f"Starting background processing for {len(file_details)} file(s)", flush=True)
                    return start_background_processing("RCA generation started. You will be notified when the processing is complete.")
            else:
                return start_background_processing("Document upload and processing started. You will be notified when the processing is complete.")

        except Exception as e:
            print("exception in upload doc", e, flush=True)
            return self._create_error_response("Unknown Exception, please try again later.")
        
    def _get_current_timestamp(self):
        """
        Returns current timestamp in IST timezone.
        s
        Returns
        -------
        str
            Current timestamp in DD-MM-YYYY HH:MM:SS format
        """
        ist_timezone = pytz.timezone('Asia/Kolkata')
        current_time_ist = datetime.now(ist_timezone)
        timestamp = current_time_ist.strftime('%d-%m-%Y %H:%M:%S')
        # Clean up temporary objects
        del ist_timezone, current_time_ist
        return timestamp
    
    
    def _create_metadata(self, file_id, subject, date, user_name, file_info):
        """
        Creates metadata for document.
        
        Parameters
        ----------
        file_id : str
            File ID
        subject : str
            Document subject
        date : str
            Document date
        user_name : str
            Uploader username
        file_info : dict or None
            Additional file info
            
        Returns
        -------
        list
            List containing metadata dict
        """
        checklist_timestamp = self._get_current_timestamp()
        metadata = [{
            "id": file_id,
            "subject": subject,
            "date": date,
            "regulator_document_type": "upload_doc",
            "document_uploader": user_name,
            "checklist_timestamp": checklist_timestamp
        }]
        
        if file_info is not None:
            metadata[0].update(file_info)

        # Clean up timestamp after use
        del checklist_timestamp
        return metadata
    
    def _save_file(self, file_content, pdf_id,file_extension):
        """
        Saves the uploaded file to the specified path.

        Parameters
        ----------
        file_content : bytes
            Content of the uploaded file.
        file_path : str
            Path where the file will be saved.
        file_extension : str
            File extension (.pdf, .xls, .xlsx)
        """
        destination_folder = None
        word_file_path = None
        pdf_file_path = None
        file_path = None
        try:
            destination_folder = self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"] + "/" + self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]
            os.makedirs(destination_folder, exist_ok=True)

            # For Word files: first save locally, then convert to PDF
            if file_extension in ['.doc', '.docx']:
                word_file_path = os.path.join(destination_folder, f"{pdf_id}{file_extension}")
                with open(word_file_path, "wb") as f:
                    f.write(file_content)
                # Convert Word to PDF
                pdf_file_path = self._convert_word_to_pdf(word_file_path, destination_folder)
                return [pdf_file_path]  # return as list

            # For PDF or other files
            file_path = os.path.join(destination_folder, f"{pdf_id}{file_extension}")
            self.connector.save_pdf(file_content, file_path)
            return [file_path]  # return as list
        finally:
            # Clean up temporary path objects only if they were assigned
            if destination_folder is not None:
                del destination_folder
            if word_file_path is not None:
                del word_file_path
            if pdf_file_path is not None:
                del pdf_file_path
            if file_path is not None:
                del file_path

    def process_document(self, file_content, pdf_id, subject, date, command, task_id, user_name,
                         custom_regulator_name, file_info, file_extension, document_type, process_doc_type,
                         batch_id=None, file_index=None, total_files=None,
                         rcm_name=None, rcm_creation_date=None,
                         skip_full_processing=False, existing_batch_ids=None,
                         original_upload_type=None, upload_type=None,
                         email=None, session_data=None):
        """
        Background task to save and process a single uploaded document.
        Supports both legacy single-file calls and new batch-upload calls.

        Parameters
        ----------
        file_content : bytes
            Content of the uploaded file.
        pdf_id : str
            Unique ID (hash) of the file.
        subject : str
            Subject/title for this document.
        date : str
            Upload date string.
        command : object
            Command logic handler.
        task_id : str
            Task ID for status tracking.
        user_name : str
            Name of the uploader.
        custom_regulator_name : str
            Normalized regulator name.
        file_info : dict or None
            Excel-specific metadata; None for PDF/Word.
        file_extension : str
            File extension (.pdf, .xls, .xlsx, .doc, .docx).
        document_type : str
            Document type tag.
        process_doc_type : str
            Processing mode (e.g. "rcm", "checklist").
        batch_id : str or None
            Shared batch identifier (multi-file uploads).
        file_index : int or None
            1-based index of this file within the batch.
        total_files : int or None
            Total number of files in the batch.
        rcm_name : str or None
            RCM group name (form-level subject).
        rcm_creation_date : str or None
            Timestamp for RCM creation.
        skip_full_processing : bool
            If True, skip ingestion pipeline (document already has RCM).
        existing_batch_ids : list or None
            Previously associated batch IDs for this document.
        original_upload_type : str or None
            The upload_type stored from a prior upload.
        upload_type : str or None
            Current upload classification (user_single / user_batch / excel).
        email : str or None
            User email (used for session in legacy path).
        session_data : dict or None
            Session dict snapshot (used for session in legacy path).
        """
        file_path = None
        metadata = None
        process_doc_type_l = (process_doc_type or "").lower()
        status = None
        try:
            # self.session = {
            #     "email": "testuser@example.com",
            #     "user_name": "Test User",
            #     "username": "testuser",
            #     "workspace": "default_workspace"
            # }
            # Restore session if provided (legacy single-file path)
            if session_data is not None:
                self.session = session_data
            if email is not None:
                self._update_connector_session(email)

            print(f"[process_document] pdf_id={pdf_id}, file_index={file_index}/{total_files}, "
                  f"skip_full_processing={skip_full_processing}, batch_id={batch_id}", flush=True)

            files_in_task = total_files if total_files else 1

            # If the document already has an RCM and we only need RCM, just update batch linkage
            if skip_full_processing:
                print(f"[process_document] Skipping full processing for {pdf_id} — already has RCM", flush=True)
                # Append current batch_id to existing batch list
                all_batch_ids = list(existing_batch_ids or [])
                if batch_id and batch_id not in all_batch_ids:
                    all_batch_ids.append(batch_id)
                updates = {
                    "batch_id": all_batch_ids,
                    "status": "completed"
                }
                if upload_type and original_upload_type != upload_type:
                    updates["upload_type"] = upload_type
                self.text_db.update_metadata(id=pdf_id, updates=updates, regulator=custom_regulator_name)
                completion_meta = {
                    "id": pdf_id,
                    "batch_id": all_batch_ids,
                    "process_doc_type": process_doc_type,
                    "subject": subject,
                    "rcm_name": rcm_name or subject
                }
                self._mark_task_file_completed(task_id, files_in_task, completion_meta)
                return

            # Save file to disk / storage
            file_path = self._save_file(file_content, pdf_id, file_extension)

            # Build metadata
            metadata = self._create_metadata(pdf_id, subject, date, user_name, file_info)

            # Enrich metadata with batch fields when present
            if batch_id is not None:
                metadata[0]["batch_id"] = [batch_id]
            if rcm_name is not None:
                metadata[0]["rcm_name"] = rcm_name
            if rcm_creation_date is not None:
                metadata[0]["rcm_creation_date"] = rcm_creation_date
            if upload_type is not None:
                metadata[0]["upload_type"] = upload_type

            # Set processing status in metadata based on process_doc_type
            if process_doc_type_l:
                if "checklist" in process_doc_type_l or "auditor_checklist" in process_doc_type_l:
                    metadata[0]["status"] = "checklist_processing"
                elif "rcm" in process_doc_type_l:
                    metadata[0]["status"] = "rcm_processing"
                else:
                    metadata[0]["status"] = "processing"
            else:
                metadata[0]["status"] = "processing"

            # Update task status with process-specific in-progress state
            # so browse RCM queries can include in-flight entries.
            in_progress_status = metadata[0].get("status", "processing")
            self.text_db.update_upload_status(task_id, in_progress_status, metadata[0])

            # Adjust file path for Azure storage if needed
            if self.upload_cfg["DESTINATION_TYPE"] == "AZURESTORE":
                file_path = [self.upload_cfg[self.upload_cfg["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"] + "/" + pdf_id + ".pdf"]

            # Run the ingestion / processing pipeline
            self.data_loader.run(
                files_to_be_processed=file_path,
                metas_to_be_processed=metadata,
                custom_regulator_name=custom_regulator_name,
                file_info=file_info,
                parallel=False,
                document_type=document_type,
                process_doc_type=process_doc_type
            )

            # Mark as completed
            status = {"status": "completed"}
            if batch_id is not None:
                existing = existing_batch_ids or []
                if batch_id not in existing:
                    existing.append(batch_id)
                status["batch_id"] = existing
            if upload_type is not None:
                status["upload_type"] = upload_type
            self.text_db.update_metadata(id=pdf_id, updates=status, regulator=custom_regulator_name)
            completion_meta = metadata[0].copy() if metadata and len(metadata) > 0 else {}
            completion_meta["process_doc_type"] = process_doc_type
            if rcm_name:
                completion_meta["rcm_name"] = rcm_name
            self._mark_task_file_completed(task_id, files_in_task, completion_meta)

        except Exception as e:
            print("error in process_document", e, flush=True)
            self.logger.exception(f"Error in process_document: {e}")
            self.text_db.update_upload_status(task_id, "failed", {'id': pdf_id, 'error': str(e)})

    def _mark_task_file_completed(self, task_id, total_files, completion_meta):
        """Mark one file done; set task to completed only after all files are done."""
        total_files = total_files or 1
        with self.upload_task_tracking_lock:
            status_info = self.text_db.check_upload_status(task_id)
            if status_info and len(status_info) > 0 and status_info[0].get("status") == "failed":
                # Preserve terminal failure state; do not overwrite with processing/completed.
                return

            if task_id not in self.upload_task_tracking:
                self.upload_task_tracking[task_id] = {
                    "total": total_files,
                    "completed": 0,
                    "meta": completion_meta or {}
                }

            tracker = self.upload_task_tracking[task_id]
            tracker["completed"] += 1

            # Keep the most recent metadata (contains rcm_name/process_doc_type for check_status response).
            if completion_meta:
                tracker["meta"] = completion_meta

            if tracker["completed"] >= tracker["total"]:
                self.text_db.update_upload_status(task_id, "completed", tracker["meta"])
                del self.upload_task_tracking[task_id]
            else:
                # Keep task in process-specific in-progress state until all files finish.
                meta = tracker.get("meta", {}) or {}
                process_doc_type = (meta.get("process_doc_type") or "").lower()
                if "rcm" in process_doc_type:
                    in_progress_status = "rcm_processing"
                elif "checklist" in process_doc_type or "auditor_checklist" in process_doc_type:
                    in_progress_status = "checklist_processing"
                else:
                    in_progress_status = "processing"
                self.text_db.update_upload_status(task_id, in_progress_status, meta)

    def _handle_completed_status(self, status_info):
        """
        Handles completed document status.
        
        Parameters
        ----------
        status_info : list
            Status information
            
        Returns
        -------
        tuple
            Response and status code
        """
        subject = status_info[0]['meta'].get('subject')
        res = jsonify({
            "content_type": "DzTextUiComponent",
            "content": {"title": subject},
        })
        # Clean up subject after use
        del subject
        return res, 200
    
    def check_status(self):
        """Check the status of a document processing task.

        Returns:
            200: Processing completed successfully
            202: Processing in progress
            404: Task ID not found (may already be cleaned up after completion)
            500: Processing failed or error occurred
        """
        try:
            task_id = request.args.get('task_id')
            if not task_id:
                print("ERROR: No task_id provided to check_status", flush=True)
                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {"asstresponse": "Missing task ID parameter"},
                    "status": "error"
                }), 400

            print(f"Checking status for task_id: {task_id}", flush=True)
            status_info = self.text_db.check_upload_status(task_id)

            if len(status_info) > 0:
                status = status_info[0]['status']
                meta = status_info[0].get('meta', {})
                print(f"Task {task_id} status: {status}", flush=True)

                # Determine processing_type and subject/rcm_name
                processing_type = None
                subject_or_rcm_name = None
                
                if status in ['checklist_processing', 'rcm_processing', 'completed', 'processing']:
                    # Priority 1: Check process_doc_type from upload entry metadata (most reliable)
                    process_doc_type = meta.get('process_doc_type', '')
                    if process_doc_type:
                        if 'rcm' in process_doc_type.lower():
                            processing_type = 'rcm'
                            subject_or_rcm_name = meta.get('rcm_name') or meta.get('subject')
                        elif 'checklist' in process_doc_type.lower() or 'auditor_checklist' in process_doc_type.lower():
                            processing_type = 'checklist'
                            subject_or_rcm_name = meta.get('subject')

                    # Priority 2: Check status field if process_doc_type not available
                    if not processing_type:
                        if status == 'checklist_processing':
                            processing_type = 'checklist'
                            subject_or_rcm_name = meta.get('subject')
                        elif status == 'rcm_processing':
                            processing_type = 'rcm'
                            subject_or_rcm_name = meta.get('rcm_name') or meta.get('subject')

                    # Priority 3: Fallback to metadata fields (least reliable)
                    if not processing_type:
                        if meta.get('rcm_name'):
                            processing_type = 'rcm'
                            subject_or_rcm_name = meta.get('rcm_name')
                        elif meta.get('subject'):
                            processing_type = 'checklist'
                            subject_or_rcm_name = meta.get('subject')

                if status == 'completed':
                    # Check if this was a batch upload with partial failures
                    batch_summary = meta.get('batch_summary')
                    response_data = {
                        "status": "complete"
                    }
                    
                    # Add processing type and subject/rcm_name if available
                    if processing_type:
                        response_data["processing_type"] = processing_type
                    if subject_or_rcm_name:
                        response_data["subject" if processing_type == 'checklist' else "rcm_name"] = subject_or_rcm_name
                    
                    if batch_summary and batch_summary.get('failed', 0) > 0:
                        # Batch completed but some files failed
                        failed_count = batch_summary['failed']
                        total_count = batch_summary['total']
                        print(f"Batch {task_id} completed with {failed_count}/{total_count} failures", flush=True)

                        response_data["batch_summary"] = {
                            "total": total_count,
                            "succeeded": batch_summary['succeeded'],
                            "failed": failed_count,
                            "message": f"Batch processing completed: {batch_summary['succeeded']}/{total_count} files succeeded, {failed_count} failed"
                        }
                    
                    return jsonify(response_data), 200

                elif status == 'failed':
                    # Extract detailed error message from metadata if available
                    error_details = meta.get('error_message', 'Unknown error occurred')
                    error_type = meta.get('error_type', 'UnknownError')
                    
                    print(f"ERROR: Task {task_id} failed - {error_details}", flush=True)

                    # Build response in consistent format
                    response_data = {
                        "status": "failed",
                        "error_message": error_details,
                        "error_type": error_type
                    }
                    
                    # Add processing type info for consistency
                    if processing_type:
                        response_data["processing_type"] = processing_type
                    if subject_or_rcm_name:
                        response_data["subject" if processing_type == 'checklist' else "rcm_name"] = subject_or_rcm_name
                    
                    # Add document_id if available
                    if meta.get('id'):
                        response_data["document_id"] = meta.get('id')

                    return jsonify(response_data), 500

                elif status in ['accepted', 'processing', 'in_progress', 'checklist_processing', 'rcm_processing']:
                    response_data = {
                        "status": "processing"
                    }
                    
                    # Add processing type and subject/rcm_name if available
                    if processing_type:
                        response_data["processing_type"] = processing_type
                    if subject_or_rcm_name:
                        response_data["subject" if processing_type == 'checklist' else "rcm_name"] = subject_or_rcm_name
                    
                    return jsonify(response_data), 202

                else:
                    # Unknown status
                    print(f"WARNING: Unknown status '{status}' for task {task_id}", flush=True)
                    return jsonify({"status": "processing"}), 202

            else:
                # Task ID not found in upload status table
                # This could mean:
                # 1. Task was completed and cleaned up from docupload table
                # 2. Invalid task ID was provided
                # 3. Task is very old and was purged from the system
                print(f"WARNING: Task {task_id} not found in docupload table", flush=True)

                # Since task entries may be cleaned up after completion,
                # we can't definitively say if the task failed or succeeded.
                # The frontend will handle this by refreshing the browse list
                # so the user can see if their documents were processed.

                return jsonify({
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "Task not found. Processing may have already completed. Please check the document list to verify your upload."
                    },
                    "status": "not_found"
                }), 404

        except Exception as e:
            self.logger.exception(f"Error in check_status: {e}")
            # Clean up before returning on error
            if task_id is not None:
                del task_id
            if status_info is not None:
                del status_info
            if status is not None:
                del status
            return jsonify({'error': 'Unable to check document status at the moment.'}), 500
    
    def _update_connector_session(self, user_name):
        """Update the connector's subscription handler session with current user info."""
        current_session = None
        try:
            if hasattr(self.connector, 'subscription_handler') and self.connector.subscription_handler:
                # Get current Flask session
                from flask import session as flask_session, has_request_context
                
                current_session = {}
                
                # Try to get session from Flask first
                if has_request_context():
                    try:
                        current_session = dict(flask_session)
                        print(f"✅ Got Flask session: {list(current_session.keys())}", flush=True)
                    except Exception as e:
                        print(f"⚠️ Could not access Flask session: {e}", flush=True)
                
                # Ensure user email is in session
                if not current_session.get('email') and user_name:
                    current_session['email'] = user_name
                    current_session['username'] = user_name
                    current_session['user_name'] = user_name
                    
                # Also use the wrapper's session if available
                if hasattr(self, 'session') and self.session:
                    for key, value in self.session.items():
                        if key not in current_session:
                            current_session[key] = value
                            
                print(f"✅ Final session to update: {list(current_session.keys())}", flush=True)
                
                # Update the subscription handler's session
                self.connector.subscription_handler.session = current_session
                print(f"✅ Updated subscription handler session with user: {current_session.get('email', 'no-email')}", flush=True)
                
        except Exception as e:
            print(f"❌ Error updating connector session: {e}", flush=True)
        finally:
            # Clean up temporary session object only if it was created
            if current_session is not None:
                del current_session
    
    def _convert_word_to_pdf(self, input_file: str, upload_folder) -> str:
        """
        Converts a Word document (DOC/DOCX) to a PDF using LibreOffice in headless mode.
        Returns the file path of the converted PDF.
        """
        output_folder = None
        command = None
        base_name = None
        pdf_file = None
        try:
            output_folder = upload_folder
            command = [
                'libreoffice',
                '--headless',
                "--convert-to", "pdf",
                "--outdir", output_folder,
                input_file
            ]

            subprocess.run(command, check=False)
            base_name = os.path.splitext(os.path.basename(input_file))[0]
            pdf_file = os.path.join(output_folder, f"{base_name}.pdf")
            logging.info(f"Converted {input_file} to {pdf_file}")
            return pdf_file
        finally:
            # Clean up temporary objects only if they were assigned
            if output_folder is not None:
                del output_folder
            if command is not None:
                del command
            if base_name is not None:
                del base_name
