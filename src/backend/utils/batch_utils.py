"""Utility functions for batch_id management."""

from typing import List, Optional, Any


def normalize_batch_id_to_list(batch_id: Any) -> List[str]:
    """
    Convert batch_id to list format (backward compatible).

    Handles multiple formats:
    - None -> []
    - string -> [string]
    - list -> list (unchanged)

    Args:
        batch_id: Can be string, list, or None

    Returns:
        List of batch_id strings
    """
    if batch_id is None:
        return []
    elif isinstance(batch_id, str):
        return [batch_id]
    elif isinstance(batch_id, list):
        return batch_id
    else:
        return []


def update_batch_id_list(
    pdf_id: str,
    new_batch_id: str,
    text_db,
    regulator: str,
    timestamp: Optional[str] = None,
    rcm_name: Optional[str] = None
) -> List[str]:
    """
    Atomically append new_batch_id to existing batch_id list with parallel timestamp and rcm_name.

    This function maintains three parallel arrays:
    - batch_id: [uuid1, uuid2, ...]
    - batch_timestamps: [timestamp1, timestamp2, ...]
    - batch_rcm_names: [name1, name2, ...]

    Args:
        pdf_id: Document ID
        new_batch_id: New batch ID to append
        text_db: Database handler instance
        regulator: Regulator name
        timestamp: Optional timestamp for this batch (rcm_creation_date)
        rcm_name: Optional RCM name for this batch

    Returns:
        Updated batch_id list

    Raises:
        ValueError: If document not found in database
    """
    # Retrieve current metadata
    query = "SELECT meta FROM docmeta WHERE id = :pdf_id"
    result = text_db.execute_query(query, {'pdf_id': pdf_id})

    if not result:
        raise ValueError(f"Document {pdf_id} not found in database")

    current_meta = result[0]['meta']

    # Get current batch_id list (normalized to list format)
    batch_id_list = normalize_batch_id_to_list(current_meta.get('batch_id'))

    # Get current batch_timestamps list (normalized to list format)
    batch_timestamps = current_meta.get('batch_timestamps', [])
    if not isinstance(batch_timestamps, list):
        batch_timestamps = [batch_timestamps] if batch_timestamps else []

    # Get current batch_rcm_names list (normalized to list format)
    batch_rcm_names = current_meta.get('batch_rcm_names', [])
    if not isinstance(batch_rcm_names, list):
        batch_rcm_names = [batch_rcm_names] if batch_rcm_names else []

    # FIX: Ensure parallel arrays match the length of batch_id_list
    # If arrays are longer, truncate them. If shorter, pad with None.
    # This fixes corrupted data from previous runs
    if len(batch_rcm_names) > len(batch_id_list):
        print(f"[batch_utils] WARNING: batch_rcm_names has {len(batch_rcm_names)} elements but batch_id has {len(batch_id_list)}. Truncating...", flush=True)
        batch_rcm_names = batch_rcm_names[:len(batch_id_list)]
    elif len(batch_rcm_names) < len(batch_id_list):
        print(f"[batch_utils] WARNING: batch_rcm_names has {len(batch_rcm_names)} elements but batch_id has {len(batch_id_list)}. Padding...", flush=True)
        # Backfill missing entries with existing rcm_name (for legacy individual RCMs)
        existing_rcm_name = current_meta.get('rcm_name')
        individual_rcm_name = current_meta.get('individual_rcm_name')

        # Prefer individual_rcm_name over rcm_name for backfilling
        backfill_name = individual_rcm_name if individual_rcm_name is not None else existing_rcm_name

        while len(batch_rcm_names) < len(batch_id_list):
            # For first missing element, use existing name if available
            if len(batch_rcm_names) == 0 and backfill_name is not None:
                batch_rcm_names.append(backfill_name)
                print(f"[batch_utils] Backfilled index 0 with existing name: {backfill_name}", flush=True)
            else:
                batch_rcm_names.append(None)
                print(f"[batch_utils] WARNING: Cannot backfill index {len(batch_rcm_names)-1}, no rcm_name found. Using None.", flush=True)

    if len(batch_timestamps) > len(batch_id_list):
        print(f"[batch_utils] WARNING: batch_timestamps has {len(batch_timestamps)} elements but batch_id has {len(batch_id_list)}. Truncating...", flush=True)
        batch_timestamps = batch_timestamps[:len(batch_id_list)]
    elif len(batch_timestamps) < len(batch_id_list):
        print(f"[batch_utils] WARNING: batch_timestamps has {len(batch_timestamps)} elements but batch_id has {len(batch_id_list)}. Padding...", flush=True)
        # Backfill missing entries with existing rcm_creation_date (for legacy individual RCMs)
        existing_timestamp = current_meta.get('rcm_creation_date')
        while len(batch_timestamps) < len(batch_id_list):
            # For first missing element, use existing timestamp if available
            if len(batch_timestamps) == 0 and existing_timestamp is not None:
                batch_timestamps.append(existing_timestamp)
                print(f"[batch_utils] Backfilled index 0 with existing rcm_creation_date: {existing_timestamp}", flush=True)
            else:
                batch_timestamps.append(None)
                print(f"[batch_utils] WARNING: Cannot backfill index {len(batch_timestamps)-1}, no timestamp found. Using None.", flush=True)

    # Append new batch_id if not already present (prevent duplicates)
    if new_batch_id not in batch_id_list:
        batch_id_list.append(new_batch_id)
        batch_timestamps.append(timestamp)
        batch_rcm_names.append(rcm_name)
        print(f"[batch_utils] APPENDING new batch_id {new_batch_id} for doc {pdf_id}", flush=True)
        print(f"[batch_utils] After append - batch_id_list: {batch_id_list}", flush=True)
        print(f"[batch_utils] After append - batch_rcm_names: {batch_rcm_names}", flush=True)
        print(f"[batch_utils] After append - batch_timestamps: {batch_timestamps}", flush=True)
    else:
        # If batch_id already exists, update its timestamp and rcm_name at the same index
        idx = batch_id_list.index(new_batch_id)
        # Ensure lists are long enough
        while len(batch_timestamps) <= idx:
            batch_timestamps.append(None)
        while len(batch_rcm_names) <= idx:
            batch_rcm_names.append(None)
        # Update at the index
        if timestamp is not None:
            batch_timestamps[idx] = timestamp
        if rcm_name is not None:
            batch_rcm_names[idx] = rcm_name
        print(f"[batch_utils] UPDATING existing batch_id {new_batch_id} at index {idx} for doc {pdf_id}", flush=True)
        print(f"[batch_utils] After update - batch_id_list: {batch_id_list}", flush=True)
        print(f"[batch_utils] After update - batch_rcm_names: {batch_rcm_names}", flush=True)
        print(f"[batch_utils] After update - batch_timestamps: {batch_timestamps}", flush=True)

    # Update metadata in database (including backward compat fields)
    updates = {
        'batch_id': batch_id_list,
        'batch_timestamps': batch_timestamps,
        'batch_rcm_names': batch_rcm_names
    }

    print(f"[batch_utils] Updating database for doc {pdf_id} with updates: {updates}", flush=True)

    # Update backward compatibility fields to always reflect the FIRST batch's values
    # (the first element in the parallel arrays)
    if len(batch_rcm_names) > 0 and batch_rcm_names[0] is not None:
        updates['rcm_name'] = batch_rcm_names[0]
    if len(batch_timestamps) > 0 and batch_timestamps[0] is not None:
        updates['rcm_creation_date'] = batch_timestamps[0]

    text_db.update_metadata(id=pdf_id, updates=updates, regulator=regulator)

    return batch_id_list


def should_preserve_upload_type(existing_upload_type: Optional[str], new_upload_type: str) -> str:
    """
    Determine final upload_type when document is re-uploaded.

    Rule: Once "user_single", always "user_single" (takes precedence).
    This ensures standalone documents remain visible in "All Documents" view
    even when re-uploaded as part of a batch.

    Args:
        existing_upload_type: Original upload type from database
        new_upload_type: New upload type for current upload

    Returns:
        Final upload_type to use
    """
    if existing_upload_type == "user_single":
        return "user_single"  # Preserve standalone status (highest priority)
    elif existing_upload_type is None:
        return new_upload_type  # First time upload, use new type
    else:
        return existing_upload_type  # Keep original type
