def create_metadata(id,user_name,text_db):
        """Create metadata dictionary from input mapping."""
        #write a query to extract id, subject, date, regulator, doc_type from metadata ie from doctext
        res = text_db.execute_query("""SELECT meta->>'id' as id,
                                           meta->>'subject' as subject,
                                           meta->>'date' as date,
                                           meta->>'regulator' as regulator,
                                           meta->>'regulator_document_type' as regulator_document_type,
                                           meta->>'checklist_timestamp' as checklist_timestamp
                                    FROM docmeta
                                    WHERE id = :id""", {"id": id})

        metadata = {  # noqa: F811
            "id": id,
            "subject": res[0]['subject'],
            "date": res[0]['date'],
            "regulator_document_type": res[0]['regulator_document_type'],
            "document_uploader": user_name,
            "checklist_timestamp": res[0]['checklist_timestamp']
        }

        return metadata