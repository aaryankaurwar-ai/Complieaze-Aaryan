from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text

from src.backend.core.handler import graphdb_handler


class DataPipelineReport:
    def __init__(self, cfg):
        self.cfg = cfg
        self.graph_db = graphdb_handler(config=cfg)
        self.textdb_engine = self._build_engine("TEXTDB")

    def _build_engine(self, db_key):
        db_cfg = self.cfg["RDBMS"][db_key]
        password_key = f"{db_key}_PASSWORD"
        password = quote_plus(str(self.cfg["RDBMS_PASSWORD"][password_key]))
        db_url = (
            f"{db_cfg['RDBMS_NAME']}://{db_cfg['USERNAME']}:{password}"
            f"@{db_cfg['HOST']}:{db_cfg['PORT']}/{db_cfg['DATABASE_NAME']}"
        )
        return create_engine(db_url)

    def _execute_query(self, engine, query, params=None):
        with engine.connect() as conn:
            return pd.read_sql_query(text(query), conn, params=params or {})

    def _get_document_details(self, doc_id, fallback_document):
        query = """
        SELECT
            id AS doc_id,
            regulator AS source_regulator,
            COALESCE(
                meta->>'subject',
                meta->>'title',
                meta->>'titles',
                meta->>'document_name',
                meta->>'doc_name',
                meta->>'short_description',
                meta->>'circular_number',
                id
            ) AS document_name
        FROM docmeta
        WHERE id = :doc_id
        """
        df = self._execute_query(self.textdb_engine, query, {"doc_id": doc_id})
        if df.empty:
            return {
                "doc_id": doc_id,
                "document_name": fallback_document.get("document_name", doc_id),
                "source_regulator": fallback_document.get("regulator", ""),
            }

        row = df.iloc[0].to_dict()
        return {
            "doc_id": row["doc_id"],
            "document_name": row["document_name"],
            "source_regulator": row["source_regulator"],
        }

    def _get_graph_mentions(self, doc_id):
        if not self.graph_db:
            return [], []

        query = """
        MATCH (source {id: $doc_id})-[rel]->(target)
        WHERE type(rel) IN ['refers_to', 'makes_changes_to']
        RETURN
            labels(target) AS target_labels,
            coalesce(target.document_identifier, target.subject, target.id, '') AS target_name
        """

        try:
            results = self.graph_db.run_query(query, {"doc_id": doc_id})
        except Exception:
            return [], []

        mention_names = []
        mention_types = []
        for row in results:
            target_name = str(row.get("target_name", "")).strip()
            target_labels = row.get("target_labels", [])
            if target_name:
                mention_names.append(target_name)
            for label in target_labels:
                clean_label = str(label).strip()
                if clean_label and clean_label != "CIRCULAR":
                    mention_types.append(clean_label)

        return list(dict.fromkeys(mention_names)), list(dict.fromkeys(mention_types))

    def _build_report_dataframe(self, documents):
        rows = []
        for document in documents:
            doc_id = document["doc_id"]
            document_details = self._get_document_details(doc_id, document)
            mention_names, mention_types = self._get_graph_mentions(doc_id)
            rows.append(
                {
                    "doc_id": document_details["doc_id"],
                    "document_name": document_details["document_name"],
                    "source_regulator": document_details["source_regulator"],
                    "mentioned_items": ", ".join(mention_names) if mention_names else "NA",
                    "mentioned_item_types": ", ".join(mention_types) if mention_types else "NA",
                }
            )
        return pd.DataFrame(rows)

    def generate_report(self, documents, output_dir="/tmp/complieaze_pipeline_reports"):
        output_dir_path = Path(output_dir)
        output_dir_path.mkdir(parents=True, exist_ok=True)

        report_df = self._build_report_dataframe(documents)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = output_dir_path / f"data_pipeline_report_{timestamp}.csv"
        report_df.to_csv(report_path, index=False)

        docs_with_mentions = 0 if report_df.empty else int((report_df["mentioned_items"] != "NA").sum())

        return {
            "report_period": datetime.now().strftime("%d %b %Y %H:%M:%S"),
            "summary_metrics": [
                ("Ingested Documents In This Run", len(report_df)),
                ("Documents With Mentions", docs_with_mentions),
            ],
            "generated_files": [str(report_path)],
            "report_rows": report_df.to_dict(orient="records"),
        }
