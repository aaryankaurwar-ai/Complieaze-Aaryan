# metadata_fetcher.py
from flask import request
from datetime import datetime
import re

class MetadataFetcher:
    
    def __init__(self, text_db):
        self.text_db = text_db
        self.base_query = "SELECT d.meta FROM docmeta d WHERE (d.meta->>'{field}' = '{value}'"
    
    # -----------------------------
    # SANITIZATION + QUERY BUILDER
    # -----------------------------
    def sanitize_input(self, value: str) -> str:
        return re.sub(r"(['\"\\])", r"\\\1", value)

    def build_query(self, field: str, value: str):
        sanitized = self.sanitize_input(value)
        return self.base_query.format(field=field, value=sanitized)

    def convert_date_format(self, date_str):
        if not date_str:
            return None
        try:
            return datetime.strptime(date_str, "%d-%m-%Y").strftime("%d-%m-%Y")
        except:
            return date_str
    
    # -----------------------------
    # EXTRACT CIRUCLAR NUMBER FROM CONTEXT
    # -----------------------------
    def extract_circular_number(self, session, user_input, context_document):
        # CLI style input
        if user_input:
            # If user_input is a string, split it into a list
            if isinstance(user_input, str):
                user_input = user_input.split()

            # Extract everything after the command (e.g., after "/rcm")
            if len(user_input) > 1:
                return " ".join(user_input[1:]).replace(" ", "").strip()

        # Direct UI click
        if context_document:
            return context_document.replace(" ", "").strip()

        # Stored from previous call
        return (session.get("context_document") or "").replace(" ", "").strip()

    # -----------------------------
    # MAIN DOCUMENT FETCHER
    # -----------------------------
    def fetch_metadata(self, circular_number, context_date, regulators):
        """Runs all queries used by both Action and Rcm"""

        circular_number = circular_number.replace(" ", "").strip()
        print(f"[DEBUG] fetch_metadata called with:", flush=True)
        print(f"  - circular_number: '{circular_number}'", flush=True)
        print(f"  - context_date: '{context_date}'", flush=True)
        print(f"  - regulators: '{regulators}'", flush=True)
        metadatas = []

        # ----------------------------------------
        # Query 1: Exact match and date filter
        # ----------------------------------------
        if context_date:
            query = (
                self.build_query('norm_number', circular_number) +
                f" OR REPLACE(d.meta->>'circular_number',' ','') LIKE '%{self.sanitize_input(circular_number)}')" +
                f" AND d.meta->>'date' = '{self.sanitize_input(context_date)}'" +
                f" AND regulator IN ('{regulators}');"
            )
            metadatas = self.text_db.execute_query(query)

            if len(metadatas) < 1:
                context_date = self.convert_date_format(context_date)
                query = (
                    self.build_query('norm_number', circular_number) +
                    f" OR REPLACE(d.meta->>'circular_number',' ','') LIKE '%{self.sanitize_input(circular_number)}')" +
                    f" AND d.meta->>'date' = '{context_date}'" +
                    f" AND regulator IN ('{regulators}');"
                )
                metadatas = self.text_db.execute_query(query)

        # ----------------------------------------
        # Query 2: Without date
        # ----------------------------------------
        if len(metadatas) < 1:
            query = (
                self.build_query('norm_number', circular_number) +
                f" OR REPLACE(d.meta->>'circular_number',' ','') LIKE '%{self.sanitize_input(circular_number)}')" +
                f" AND regulator IN ('{regulators}');"
            )
            print(f"[DEBUG] Query 2 (without date): {query}", flush=True)
            metadatas = self.text_db.execute_query(query)
            print(f"[DEBUG] Query 2 results: {len(metadatas)} documents found", flush=True)

        # ----------------------------------------
        # Query 3: Match by subject
        # ----------------------------------------
        if len(metadatas) < 1:
            query = (
                self.build_query('norm_subject', circular_number) +
                f" OR REPLACE(d.meta->>'subject',' ','') LIKE '%{self.sanitize_input(circular_number)}')" +
                f" AND regulator IN ('{regulators}');"
            )
            print(f"[DEBUG] Query 3 (by subject): {query}", flush=True)
            metadatas = self.text_db.execute_query(query)
            print(f"[DEBUG] Query 3 results: {len(metadatas)} documents found", flush=True)

        # ----------------------------------------
        # Query 4: Match by subject without regulator filter (fallback for debugging)
        # ----------------------------------------
        if len(metadatas) < 1:
            query = (
                self.build_query('norm_subject', circular_number) +
                f" OR REPLACE(d.meta->>'subject',' ','') LIKE '%{self.sanitize_input(circular_number)}');"
            )
            print(f"[DEBUG] Query 4 (by subject, no regulator filter): {query}", flush=True)
            metadatas = self.text_db.execute_query(query)
            print(f"[DEBUG] Query 4 results: {len(metadatas)} documents found", flush=True)
            if len(metadatas) > 0:
                print(f"[DEBUG] WARNING: Documents found without regulator filter!", flush=True)
                print(f"[DEBUG] Check if regulator '{regulators}' matches the documents in DB", flush=True)

        return metadatas
