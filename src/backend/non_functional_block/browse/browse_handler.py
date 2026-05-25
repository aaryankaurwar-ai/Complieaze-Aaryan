"""browse handler module."""

from datetime import datetime

from src.backend.core.handler import (
    embedding_handler,
    relationaldb_handler,
    vectordb_handler,
)
from dynaconf import Dynaconf


metadata_query = """SELECT * FROM docmeta order by id LIMIT :limit OFFSET :offset;"""

search_by_type_query = """
WITH filtered_docs AS (
    SELECT *
    FROM docmeta
    WHERE meta->>'regulator_document_type' ILIKE '%{doc_type}%'
    AND (
        (meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$'
        OR meta->>'status' = 'rcm_processing'
        OR meta->>'status' = 'checklist_processing'
        OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
    )
    AND regulator IN ({regulator})
    AND (
        meta->>'upload_type' = 'user_single'
        OR meta->>'upload_type' = 'user_batch'
        OR meta->>'upload_type' = 'regulator'
        OR NOT (meta ? 'upload_type')
        OR NOT (meta ? 'batch_id')
    )
),
total_count_cte AS (
    SELECT COUNT(*) as total_count FROM filtered_docs
)
SELECT
    (SELECT total_count FROM total_count_cte) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'batch_id', COALESCE(meta->'batch_id', NULL),
       'upload_type', COALESCE(meta->>'upload_type', NULL),
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps'
   ) AS meta
FROM filtered_docs
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_by_topic_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'topic' ILIKE '%{topic}%'
     AND regulator IN ({regulator})
     AND (
         meta->>'upload_type' = 'user_single'
         OR meta->>'upload_type' = 'regulator'
         OR NOT (meta ? 'upload_type')
         OR NOT (meta ? 'batch_id')
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'batch_id', COALESCE(meta->'batch_id', NULL),
       'upload_type', COALESCE(meta->>'upload_type', NULL),
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps'
   ) AS meta
FROM docmeta
WHERE meta->>'topic' ILIKE '%{topic}%'
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    meta->>'upload_type' = 'user_single'
    OR meta->>'upload_type' = 'user_batch'
    OR meta->>'upload_type' = 'regulator'
    OR NOT (meta ? 'upload_type')
    OR NOT (meta ? 'batch_id')
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_by_title_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'subject' ILIKE '%%{title}%%'
     AND regulator IN ({regulator})
     AND (
         meta->>'upload_type' = 'user_single'
         OR meta->>'upload_type' = 'regulator'
         OR NOT (meta ? 'upload_type')
         OR NOT (meta ? 'batch_id')
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'batch_id', COALESCE(meta->'batch_id', NULL),
       'upload_type', COALESCE(meta->>'upload_type', NULL),
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps'
   ) AS meta
FROM docmeta
WHERE meta->>'subject' ILIKE '%%{title}%%'
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    meta->>'upload_type' = 'user_single'
    OR meta->>'upload_type' = 'user_batch'
    OR meta->>'upload_type' = 'regulator'
    OR NOT (meta ? 'upload_type')
    OR NOT (meta ? 'batch_id')
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

all_documents = """
WITH filtered_docs AS (
    SELECT *
    FROM docmeta
    WHERE meta->>'subject' IS NOT NULL
    AND regulator IN ({regulator})
    AND (
        (meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$'
        OR meta->>'status' = 'rcm_processing'
        OR meta->>'status' = 'checklist_processing'
        OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
    )
    AND (
        meta->>'upload_type' = 'user_single'
        OR meta->>'upload_type' = 'user_batch'
        OR meta->>'upload_type' = 'regulator'
        OR NOT (meta ? 'upload_type')
        OR NOT (meta ? 'batch_id')
    )
),
total_count_cte AS (
    SELECT COUNT(*) as total_count FROM filtered_docs
)
SELECT
    (SELECT total_count FROM total_count_cte) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'batch_id', COALESCE(meta->'batch_id', NULL),
       'upload_type', COALESCE(meta->>'upload_type', NULL),
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'checklist_status', CASE
           WHEN meta->'auditor_checklist' IS NOT NULL
           AND meta->'auditor_checklist' != 'null'::jsonb
           AND meta->'auditor_checklist' != '{{}}'::jsonb
           AND meta->'auditor_checklist' != '[]'::jsonb
           THEN true ELSE false END,
       'rcm_status', CASE
           WHEN meta->'risk_control_matrix' IS NOT NULL
           AND meta->'risk_control_matrix' != 'null'::jsonb
           AND meta->'risk_control_matrix' != '{{}}'::jsonb
           AND meta->'risk_control_matrix' != '[]'::jsonb
           THEN true ELSE false END
   ) AS meta
FROM filtered_docs
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_date_circular_number = """
WITH circular_query AS (
    SELECT *
    FROM docmeta
    WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
    AND regulator IN ({regulator})
    AND (
        meta->>'upload_type' = 'user_single'
        OR meta->>'upload_type' = 'regulator'
        OR NOT (meta ? 'upload_type')
        OR NOT (meta ? 'batch_id')
    )
),
time_range_query AS (
    SELECT *
    FROM docmeta
    WHERE
      CASE
        WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
          to_date(meta->>'date', 'DD-MM-YYYY')
        ELSE
          NULL
      END IS NOT NULL
      AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
      AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
      AND (
          meta->>'upload_type' = 'user_single'
          OR meta->>'upload_type' = 'regulator'
          OR NOT (meta ? 'upload_type')
          OR NOT (meta ? 'batch_id')
      )
)
SELECT
    (SELECT COUNT(*)
     FROM circular_query cq
     INNER JOIN time_range_query tq
     ON cq.id = tq.id) AS total_count,
    cq.id,
    cq.regulator,
    jsonb_build_object(
        'table_circular_number', cq.meta->>'table_circular_number',
        'circular_number', cq.meta->>'circular_number',
        'subject', cq.meta->>'subject',
        'date', cq.meta->>'date',
        'regulator_document_type', cq.meta->>'regulator_document_type',
        'status', cq.meta->>'status',
        'document_uploader', cq.meta->>'document_uploader',
        'checklist_timestamp', cq.meta->>'checklist_timestamp',
        'auditor_checklist', cq.meta->'auditor_checklist',
        'risk_control_matrix', cq.meta->'risk_control_matrix',
        'batch_id', COALESCE(cq.meta->'batch_id', NULL),
        'upload_type', COALESCE(cq.meta->>'upload_type', NULL),
        'batch_rcm_names', cq.meta->'batch_rcm_names',
        'batch_timestamps', cq.meta->'batch_timestamps'
    ) AS meta
FROM circular_query cq
INNER JOIN time_range_query tq
ON cq.id = tq.id
ORDER BY TO_DATE(cq.meta->>'date', 'DD-MM-YYYY') DESC, cq.meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_by_circular_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
     AND regulator IN ({regulator})
     AND (
         meta->>'upload_type' = 'user_single'
         OR meta->>'upload_type' = 'regulator'
         OR NOT (meta ? 'upload_type')
         OR NOT (meta ? 'batch_id')
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'batch_id', COALESCE(meta->'batch_id', NULL),
       'upload_type', COALESCE(meta->>'upload_type', NULL),
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps'
   ) AS meta
FROM docmeta
WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    meta->>'upload_type' = 'user_single'
    OR meta->>'upload_type' = 'user_batch'
    OR meta->>'upload_type' = 'regulator'
    OR NOT (meta ? 'upload_type')
    OR NOT (meta ? 'batch_id')
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_in_time_range_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE
       CASE
         WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
           to_date(meta->>'date', 'DD-MM-YYYY')
         ELSE
           NULL
       END IS NOT NULL
       AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
       AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
       AND regulator IN ({regulator})
       AND (
           meta->>'upload_type' = 'user_single'
           OR meta->>'upload_type' = 'regulator'
           OR NOT (meta ? 'upload_type')
           OR NOT (meta ? 'batch_id')
       )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'batch_id', COALESCE(meta->'batch_id', NULL),
       'upload_type', COALESCE(meta->>'upload_type', NULL),
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps'
    ) AS meta
FROM docmeta
WHERE
  CASE
    WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
      to_date(meta->>'date', 'DD-MM-YYYY')
    ELSE
      NULL
  END IS NOT NULL
  AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
  AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
  AND regulator IN ({regulator})
  AND (
      meta->>'upload_type' = 'user_single'
      OR meta->>'upload_type' = 'regulator'
      OR NOT (meta ? 'upload_type')
      OR NOT (meta ? 'batch_id')
  )
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_by_context_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'id' IN ({ids})
     AND regulator IN ({regulator})
     AND (
         meta->>'upload_type' = 'user_single'
         OR meta->>'upload_type' = 'regulator'
         OR NOT (meta ? 'upload_type')
         OR NOT (meta ? 'batch_id')
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'batch_id', COALESCE(meta->'batch_id', NULL),
       'upload_type', COALESCE(meta->>'upload_type', NULL),
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps'
   ) AS meta
FROM docmeta
WHERE meta->>'id' IN ({ids})
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    meta->>'upload_type' = 'user_single'
    OR meta->>'upload_type' = 'user_batch'
    OR meta->>'upload_type' = 'regulator'
    OR NOT (meta ? 'upload_type')
    OR NOT (meta ? 'batch_id')
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_context_date = """
WITH time_range_query AS (
    SELECT id
    FROM docmeta
    WHERE
      CASE
        WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
          to_date(meta->>'date', 'DD-MM-YYYY')
        ELSE
          NULL
      END IS NOT NULL
      AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
      AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
      AND (
          meta->>'upload_type' = 'user_single'
          OR meta->>'upload_type' = 'regulator'
          OR NOT (meta ? 'upload_type')
          OR NOT (meta ? 'batch_id')
      )
),
context_query AS (
    SELECT id
    FROM docmeta
    WHERE meta->>'id' IN ({ids})
    AND regulator IN ({regulator})
    AND (
        meta->>'upload_type' = 'user_single'
        OR meta->>'upload_type' = 'regulator'
        OR NOT (meta ? 'upload_type')
        OR NOT (meta ? 'batch_id')
    )
)
SELECT
    (SELECT COUNT(*)
     FROM time_range_query trq
     INNER JOIN context_query cq
     ON trq.id = cq.id) AS total_count,
    dm.id,
    dm.regulator,
    jsonb_build_object(
        'table_circular_number', dm.meta->>'table_circular_number',
        'circular_number', dm.meta->>'circular_number',
        'subject', dm.meta->>'subject',
        'date', dm.meta->>'date',
        'regulator_document_type', dm.meta->>'regulator_document_type',
        'status', dm.meta->>'status',
        'document_uploader', dm.meta->>'document_uploader',
        'checklist_timestamp', dm.meta->>'checklist_timestamp',
        'auditor_checklist', dm.meta->'auditor_checklist',
        'risk_control_matrix', dm.meta->'risk_control_matrix',
        'batch_id', COALESCE(dm.meta->'batch_id', NULL),
        'upload_type', COALESCE(dm.meta->>'upload_type', NULL),
        'batch_rcm_names', dm.meta->'batch_rcm_names',
        'batch_timestamps', dm.meta->'batch_timestamps'
    ) AS meta
FROM docmeta dm
INNER JOIN time_range_query trq
ON dm.id = trq.id
INNER JOIN context_query cq
ON dm.id = cq.id
WHERE regulator IN ({regulator})
ORDER BY TO_DATE(dm.meta->>'date', 'DD-MM-YYYY') DESC, dm.meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""

search_title_date = """
WITH time_range_query AS (
    SELECT id
    FROM docmeta
    WHERE
      CASE
        WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
          to_date(meta->>'date', 'DD-MM-YYYY')
        ELSE
          NULL
      END IS NOT NULL
      AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
      AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
      AND (
          meta->>'upload_type' = 'user_single'
          OR meta->>'upload_type' = 'regulator'
          OR NOT (meta ? 'upload_type')
          OR NOT (meta ? 'batch_id')
      )
),
title_query AS (
    SELECT id
    FROM docmeta
    WHERE meta->>'subject' ILIKE '%%{title}%%'
    AND regulator IN ({regulator})
    AND (
        meta->>'upload_type' = 'user_single'
        OR meta->>'upload_type' = 'regulator'
        OR NOT (meta ? 'upload_type')
        OR NOT (meta ? 'batch_id')
    )
)
SELECT
    (SELECT COUNT(*)
     FROM time_range_query trq
     INNER JOIN title_query tq
     ON trq.id = tq.id) AS total_count,
    dm.id,
    dm.regulator,
    jsonb_build_object(
        'table_circular_number', dm.meta->>'table_circular_number',
        'circular_number', dm.meta->>'circular_number',
        'subject', dm.meta->>'subject',
        'date', dm.meta->>'date',
        'regulator_document_type', dm.meta->>'regulator_document_type',
        'status', dm.meta->>'status',
        'document_uploader', dm.meta->>'document_uploader',
        'checklist_timestamp', dm.meta->>'checklist_timestamp',
        'auditor_checklist', dm.meta->'auditor_checklist',
        'risk_control_matrix', dm.meta->'risk_control_matrix',
        'batch_id', COALESCE(dm.meta->'batch_id', NULL),
        'upload_type', COALESCE(dm.meta->>'upload_type', NULL),
        'batch_rcm_names', dm.meta->'batch_rcm_names',
        'batch_timestamps', dm.meta->'batch_timestamps'
    ) AS meta
FROM docmeta dm
INNER JOIN time_range_query trq
ON dm.id = trq.id
INNER JOIN title_query tq
ON dm.id = tq.id
WHERE regulator IN ({regulator})
AND (
    dm.meta->>'upload_type' = 'user_single'
    OR dm.meta->>'upload_type' = 'regulator'
    OR NOT (dm.meta ? 'upload_type')
    OR NOT (dm.meta ? 'batch_id')
)
ORDER BY TO_DATE(dm.meta->>'date', 'DD-MM-YYYY') DESC, dm.meta->>'checklist_timestamp' DESC
LIMIT :limit OFFSET :offset;
"""


# ========== RCM-specific queries ==========

rcm_all_documents = """
WITH filtered_docs AS (
    SELECT *
    FROM docmeta
    WHERE meta->>'subject' IS NOT NULL
    AND regulator IN ({regulator})
    AND (
        (meta->'risk_control_matrix' IS NOT NULL
         AND meta->'risk_control_matrix' != 'null'::jsonb
         AND meta->'risk_control_matrix' != '{{}}'::jsonb
         AND meta->'risk_control_matrix' != '[]'::jsonb)
        OR (meta->'auditor_checklist' IS NOT NULL
         AND meta->'auditor_checklist' != 'null'::jsonb
         AND meta->'auditor_checklist' != '{{}}'::jsonb
         AND meta->'auditor_checklist' != '[]'::jsonb)
        OR meta->>'status' = 'rcm_processing'
        OR meta->>'status' = 'checklist_processing'
        OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
    )
    AND (
        (meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$'
        OR meta->>'status' = 'rcm_processing'
        OR meta->>'status' = 'checklist_processing'
        OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
    )
),
total_count_cte AS (
    SELECT COUNT(*) as total_count FROM filtered_docs
)
SELECT
    (SELECT total_count FROM total_count_cte) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix',
       'checklist_status', CASE
           WHEN meta->'auditor_checklist' IS NOT NULL
           AND meta->'auditor_checklist' != 'null'::jsonb
           AND meta->'auditor_checklist' != '{{}}'::jsonb
           AND meta->'auditor_checklist' != '[]'::jsonb
           THEN true ELSE false END,
       'rcm_status', COALESCE(
           meta->'rcm_status',
           CASE
               WHEN meta->'risk_control_matrix' IS NOT NULL
               AND meta->'risk_control_matrix' != 'null'::jsonb
               AND meta->'risk_control_matrix' != '{{}}'::jsonb
               AND meta->'risk_control_matrix' != '[]'::jsonb
               THEN 'true'::jsonb
               ELSE 'false'::jsonb
           END
       )
   ) AS meta
FROM filtered_docs
ORDER BY
    CASE
        WHEN (meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$'
        THEN TO_DATE(meta->>'date', 'DD-MM-YYYY')
        ELSE NULL
    END DESC NULLS LAST,
    COALESCE(meta->>'rcm_creation_date', meta->>'checklist_timestamp') DESC
LIMIT :limit OFFSET :offset;
"""

batch_documents_query = """
SELECT
    id,
    regulator,
    jsonb_build_object(
       'id', id,
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'status', meta->>'status',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'rcm_status', COALESCE(
           meta->'rcm_status',
           CASE
               WHEN meta->'risk_control_matrix' IS NOT NULL
               AND meta->'risk_control_matrix' != 'null'::jsonb
               AND meta->'risk_control_matrix' != '{{}}'::jsonb
               AND meta->'risk_control_matrix' != '[]'::jsonb
               THEN 'true'::jsonb
               ELSE 'false'::jsonb
           END
       )
   ) AS meta
FROM docmeta
WHERE (
    CASE
        WHEN jsonb_typeof(meta->'batch_id') = 'array'
        THEN meta->'batch_id' ? :batch_id
        WHEN jsonb_typeof(meta->'batch_id') = 'string'
        THEN meta->>'batch_id' = :batch_id
        ELSE false
    END
)
AND regulator IN ({regulator})
ORDER BY COALESCE((meta->>'file_index')::int, 0) ASC;
"""

rcm_search_by_type_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'regulator_document_type' ILIKE '%{doc_type}%'
     AND regulator IN ({regulator})
     AND (
         (meta->'risk_control_matrix' IS NOT NULL
          AND meta->'risk_control_matrix' != 'null'::jsonb
          AND meta->'risk_control_matrix' != '{{}}'::jsonb
          AND meta->'risk_control_matrix' != '[]'::jsonb)
         OR (meta->'auditor_checklist' IS NOT NULL
          AND meta->'auditor_checklist' != 'null'::jsonb
          AND meta->'auditor_checklist' != '{{}}'::jsonb
          AND meta->'auditor_checklist' != '[]'::jsonb)
         OR meta->>'status' = 'rcm_processing'
         OR meta->>'status' = 'checklist_processing'
         OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix'
   ) AS meta
FROM docmeta
WHERE meta->>'regulator_document_type' ILIKE '%{doc_type}%'
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND regulator IN ({regulator})
AND (
    (meta->'risk_control_matrix' IS NOT NULL
     AND meta->'risk_control_matrix' != 'null'::jsonb
     AND meta->'risk_control_matrix' != '{{}}'::jsonb
     AND meta->'risk_control_matrix' != '[]'::jsonb)
    OR (meta->'auditor_checklist' IS NOT NULL
     AND meta->'auditor_checklist' != 'null'::jsonb
     AND meta->'auditor_checklist' != '{{}}'::jsonb
     AND meta->'auditor_checklist' != '[]'::jsonb)
    OR meta->>'status' = 'rcm_processing'
    OR meta->>'status' = 'checklist_processing'
    OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_by_topic_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'topic' ILIKE '%{topic}%'
     AND regulator IN ({regulator})
     AND (
         (meta->'risk_control_matrix' IS NOT NULL
          AND meta->'risk_control_matrix' != 'null'::jsonb
          AND meta->'risk_control_matrix' != '{{}}'::jsonb
          AND meta->'risk_control_matrix' != '[]'::jsonb)
         OR (meta->'auditor_checklist' IS NOT NULL
          AND meta->'auditor_checklist' != 'null'::jsonb
          AND meta->'auditor_checklist' != '{{}}'::jsonb
          AND meta->'auditor_checklist' != '[]'::jsonb)
         OR meta->>'status' = 'rcm_processing'
         OR meta->>'status' = 'checklist_processing'
         OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix'
   ) AS meta
FROM docmeta
WHERE meta->>'topic' ILIKE '%{topic}%'
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    (meta->'risk_control_matrix' IS NOT NULL
     AND meta->'risk_control_matrix' != 'null'::jsonb
     AND meta->'risk_control_matrix' != '{{}}'::jsonb
     AND meta->'risk_control_matrix' != '[]'::jsonb)
    OR (meta->'auditor_checklist' IS NOT NULL
     AND meta->'auditor_checklist' != 'null'::jsonb
     AND meta->'auditor_checklist' != '{{}}'::jsonb
     AND meta->'auditor_checklist' != '[]'::jsonb)
    OR meta->>'status' = 'rcm_processing'
    OR meta->>'status' = 'checklist_processing'
    OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_by_title_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'subject' ILIKE '%%{title}%%'
     AND regulator IN ({regulator})
     AND (
         (meta->'risk_control_matrix' IS NOT NULL
          AND meta->'risk_control_matrix' != 'null'::jsonb
          AND meta->'risk_control_matrix' != '{{}}'::jsonb
          AND meta->'risk_control_matrix' != '[]'::jsonb)
         OR (meta->'auditor_checklist' IS NOT NULL
          AND meta->'auditor_checklist' != 'null'::jsonb
          AND meta->'auditor_checklist' != '{{}}'::jsonb
          AND meta->'auditor_checklist' != '[]'::jsonb)
         OR meta->>'status' = 'rcm_processing'
         OR meta->>'status' = 'checklist_processing'
         OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix'
   ) AS meta
FROM docmeta
WHERE meta->>'subject' ILIKE '%%{title}%%'
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    (meta->'risk_control_matrix' IS NOT NULL
     AND meta->'risk_control_matrix' != 'null'::jsonb
     AND meta->'risk_control_matrix' != '{{}}'::jsonb
     AND meta->'risk_control_matrix' != '[]'::jsonb)
    OR (meta->'auditor_checklist' IS NOT NULL
     AND meta->'auditor_checklist' != 'null'::jsonb
     AND meta->'auditor_checklist' != '{{}}'::jsonb
     AND meta->'auditor_checklist' != '[]'::jsonb)
    OR meta->>'status' = 'rcm_processing'
    OR meta->>'status' = 'checklist_processing'
    OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_by_circular_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
     AND regulator IN ({regulator})
     AND (
         (meta->'risk_control_matrix' IS NOT NULL
          AND meta->'risk_control_matrix' != 'null'::jsonb
          AND meta->'risk_control_matrix' != '{{}}'::jsonb
          AND meta->'risk_control_matrix' != '[]'::jsonb)
         OR (meta->'auditor_checklist' IS NOT NULL
          AND meta->'auditor_checklist' != 'null'::jsonb
          AND meta->'auditor_checklist' != '{{}}'::jsonb
          AND meta->'auditor_checklist' != '[]'::jsonb)
         OR meta->>'status' = 'rcm_processing'
         OR meta->>'status' = 'checklist_processing'
         OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix'
   ) AS meta
FROM docmeta
WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    (meta->'risk_control_matrix' IS NOT NULL
     AND meta->'risk_control_matrix' != 'null'::jsonb
     AND meta->'risk_control_matrix' != '{{}}'::jsonb
     AND meta->'risk_control_matrix' != '[]'::jsonb)
    OR (meta->'auditor_checklist' IS NOT NULL
     AND meta->'auditor_checklist' != 'null'::jsonb
     AND meta->'auditor_checklist' != '{{}}'::jsonb
     AND meta->'auditor_checklist' != '[]'::jsonb)
    OR meta->>'status' = 'rcm_processing'
    OR meta->>'status' = 'checklist_processing'
    OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_in_time_range_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE
       CASE
         WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
           to_date(meta->>'date', 'DD-MM-YYYY')
         ELSE
           NULL
       END IS NOT NULL
       AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
       AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
       AND regulator IN ({regulator})
       AND (
           (meta->'risk_control_matrix' IS NOT NULL
            AND meta->'risk_control_matrix' != 'null'::jsonb
            AND meta->'risk_control_matrix' != '{{}}'::jsonb
            AND meta->'risk_control_matrix' != '[]'::jsonb)
           OR (meta->'auditor_checklist' IS NOT NULL
            AND meta->'auditor_checklist' != 'null'::jsonb
            AND meta->'auditor_checklist' != '{{}}'::jsonb
            AND meta->'auditor_checklist' != '[]'::jsonb)
           OR meta->>'status' = 'rcm_processing'
           OR meta->>'status' = 'checklist_processing'
           OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
       )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix'
    ) AS meta
FROM docmeta
WHERE
  CASE
    WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
      to_date(meta->>'date', 'DD-MM-YYYY')
    ELSE
      NULL
  END IS NOT NULL
  AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
  AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
  AND regulator IN ({regulator})
  AND (
      (meta->'risk_control_matrix' IS NOT NULL
       AND meta->'risk_control_matrix' != 'null'::jsonb
       AND meta->'risk_control_matrix' != '{{}}'::jsonb
       AND meta->'risk_control_matrix' != '[]'::jsonb)
      OR (meta->'auditor_checklist' IS NOT NULL
       AND meta->'auditor_checklist' != 'null'::jsonb
       AND meta->'auditor_checklist' != '{{}}'::jsonb
       AND meta->'auditor_checklist' != '[]'::jsonb)
      OR meta->>'status' = 'rcm_processing'
      OR meta->>'status' = 'checklist_processing'
      OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
  )
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_by_context_query = """
SELECT
    (SELECT COUNT(*)
     FROM docmeta
     WHERE meta->>'id' IN ({ids})
     AND regulator IN ({regulator})
     AND (
         (meta->'risk_control_matrix' IS NOT NULL
          AND meta->'risk_control_matrix' != 'null'::jsonb
          AND meta->'risk_control_matrix' != '{{}}'::jsonb
          AND meta->'risk_control_matrix' != '[]'::jsonb)
         OR (meta->'auditor_checklist' IS NOT NULL
          AND meta->'auditor_checklist' != 'null'::jsonb
          AND meta->'auditor_checklist' != '{{}}'::jsonb
          AND meta->'auditor_checklist' != '[]'::jsonb)
         OR meta->>'status' = 'rcm_processing'
         OR meta->>'status' = 'checklist_processing'
         OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
     )) AS total_count,
    id,
    regulator,
    jsonb_build_object(
       'table_circular_number', meta->>'table_circular_number',
       'circular_number', meta->>'circular_number',
       'subject', meta->>'subject',
       'rcm_name', meta->>'rcm_name',
       'individual_rcm_name', meta->>'individual_rcm_name',
       'date', meta->>'date',
       'regulator_document_type', meta->>'regulator_document_type',
       'status', meta->>'status',
       'document_uploader', meta->>'document_uploader',
       'checklist_timestamp', meta->>'checklist_timestamp',
       'rcm_creation_date', meta->>'rcm_creation_date',
       'batch_id', meta->'batch_id',
       'batch_rcm_names', meta->'batch_rcm_names',
       'batch_timestamps', meta->'batch_timestamps',
       'upload_type', meta->>'upload_type',
       'auditor_checklist', meta->'auditor_checklist',
       'risk_control_matrix', meta->'risk_control_matrix'
   ) AS meta
FROM docmeta
WHERE meta->>'id' IN ({ids})
AND regulator IN ({regulator})
AND ((meta->>'date') ~ '^\d{{2}}-\d{{2}}-\d{{4}}$' OR meta->>'status' = 'rcm_processing' OR meta->>'status' = 'checklist_processing')
AND (
    (meta->'risk_control_matrix' IS NOT NULL
     AND meta->'risk_control_matrix' != 'null'::jsonb
     AND meta->'risk_control_matrix' != '{{}}'::jsonb
     AND meta->'risk_control_matrix' != '[]'::jsonb)
    OR (meta->'auditor_checklist' IS NOT NULL
     AND meta->'auditor_checklist' != 'null'::jsonb
     AND meta->'auditor_checklist' != '{{}}'::jsonb
     AND meta->'auditor_checklist' != '[]'::jsonb)
    OR meta->>'status' = 'rcm_processing'
    OR meta->>'status' = 'checklist_processing'
    OR (meta->>'upload_type' = 'user_batch' AND meta->'batch_id' IS NOT NULL)
)
ORDER BY TO_DATE(meta->>'date', 'DD-MM-YYYY') DESC, meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_date_circular_number = """
WITH circular_query AS (
    SELECT *
    FROM docmeta
    WHERE meta->>'table_circular_number' ILIKE '%{circular_number}%'
    AND regulator IN ({regulator})
    AND (
        (meta->'risk_control_matrix' IS NOT NULL
         AND meta->'risk_control_matrix' != 'null'::jsonb
         AND meta->'risk_control_matrix' != '{{}}'::jsonb
         AND meta->'risk_control_matrix' != '[]'::jsonb)
        OR (meta->'auditor_checklist' IS NOT NULL
         AND meta->'auditor_checklist' != 'null'::jsonb
         AND meta->'auditor_checklist' != '{{}}'::jsonb
         AND meta->'auditor_checklist' != '[]'::jsonb)
        OR meta->>'status' = 'rcm_processing'
        OR meta->>'status' = 'checklist_processing'
    )
),
time_range_query AS (
    SELECT *
    FROM docmeta
    WHERE
      CASE
        WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
          to_date(meta->>'date', 'DD-MM-YYYY')
        ELSE
          NULL
      END IS NOT NULL
      AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
      AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
      AND (
          (meta->'risk_control_matrix' IS NOT NULL
           AND meta->'risk_control_matrix' != 'null'::jsonb
           AND meta->'risk_control_matrix' != '{{}}'::jsonb
           AND meta->'risk_control_matrix' != '[]'::jsonb)
          OR (meta->'auditor_checklist' IS NOT NULL
           AND meta->'auditor_checklist' != 'null'::jsonb
           AND meta->'auditor_checklist' != '{{}}'::jsonb
           AND meta->'auditor_checklist' != '[]'::jsonb)
          OR meta->>'status' = 'rcm_processing'
          OR meta->>'status' = 'checklist_processing'
      )
)
SELECT
    (SELECT COUNT(*)
     FROM circular_query cq
     INNER JOIN time_range_query tq
     ON cq.id = tq.id) AS total_count,
    cq.id,
    cq.regulator,
    jsonb_build_object(
        'table_circular_number', cq.meta->>'table_circular_number',
        'circular_number', cq.meta->>'circular_number',
        'subject', cq.meta->>'subject',
        'rcm_name', cq.meta->>'rcm_name',
        'individual_rcm_name', cq.meta->>'individual_rcm_name',
        'date', cq.meta->>'date',
        'regulator_document_type', cq.meta->>'regulator_document_type',
        'status', cq.meta->>'status',
        'document_uploader', cq.meta->>'document_uploader',
        'checklist_timestamp', cq.meta->>'checklist_timestamp',
        'rcm_creation_date', cq.meta->>'rcm_creation_date',
        'batch_id', cq.meta->'batch_id',
        'batch_rcm_names', cq.meta->'batch_rcm_names',
        'batch_timestamps', cq.meta->'batch_timestamps',
        'upload_type', cq.meta->>'upload_type',
        'auditor_checklist', cq.meta->'auditor_checklist',
        'risk_control_matrix', cq.meta->'risk_control_matrix'
    ) AS meta
FROM circular_query cq
INNER JOIN time_range_query tq
ON cq.id = tq.id
ORDER BY TO_DATE(cq.meta->>'date', 'DD-MM-YYYY') DESC, cq.meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_title_date = """
WITH time_range_query AS (
    SELECT id
    FROM docmeta
    WHERE
      CASE
        WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
          to_date(meta->>'date', 'DD-MM-YYYY')
        ELSE
          NULL
      END IS NOT NULL
      AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
      AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
      AND (
          (meta->'risk_control_matrix' IS NOT NULL
           AND meta->'risk_control_matrix' != 'null'::jsonb
           AND meta->'risk_control_matrix' != '{{}}'::jsonb
           AND meta->'risk_control_matrix' != '[]'::jsonb)
          OR (meta->'auditor_checklist' IS NOT NULL
           AND meta->'auditor_checklist' != 'null'::jsonb
           AND meta->'auditor_checklist' != '{{}}'::jsonb
           AND meta->'auditor_checklist' != '[]'::jsonb)
          OR meta->>'status' = 'rcm_processing'
          OR meta->>'status' = 'checklist_processing'
      )
),
title_query AS (
    SELECT id
    FROM docmeta
    WHERE meta->>'subject' ILIKE '%%{title}%%'
    AND regulator IN ({regulator})
    AND (
        (meta->'risk_control_matrix' IS NOT NULL
         AND meta->'risk_control_matrix' != 'null'::jsonb
         AND meta->'risk_control_matrix' != '{{}}'::jsonb
         AND meta->'risk_control_matrix' != '[]'::jsonb)
        OR (meta->'auditor_checklist' IS NOT NULL
         AND meta->'auditor_checklist' != 'null'::jsonb
         AND meta->'auditor_checklist' != '{{}}'::jsonb
         AND meta->'auditor_checklist' != '[]'::jsonb)
        OR meta->>'status' = 'rcm_processing'
        OR meta->>'status' = 'checklist_processing'
    )
)
SELECT
    (SELECT COUNT(*)
     FROM time_range_query trq
     INNER JOIN title_query tq
     ON trq.id = tq.id) AS total_count,
    dm.id,
    dm.regulator,
    jsonb_build_object(
        'table_circular_number', dm.meta->>'table_circular_number',
        'circular_number', dm.meta->>'circular_number',
        'subject', dm.meta->>'subject',
        'rcm_name', dm.meta->>'rcm_name',
        'individual_rcm_name', dm.meta->>'individual_rcm_name',
        'date', dm.meta->>'date',
        'regulator_document_type', dm.meta->>'regulator_document_type',
        'status', dm.meta->>'status',
        'document_uploader', dm.meta->>'document_uploader',
        'checklist_timestamp', dm.meta->>'checklist_timestamp',
        'rcm_creation_date', dm.meta->>'rcm_creation_date',
        'batch_id', dm.meta->'batch_id',
        'batch_rcm_names', dm.meta->'batch_rcm_names',
        'batch_timestamps', dm.meta->'batch_timestamps',
        'upload_type', dm.meta->>'upload_type',
        'auditor_checklist', dm.meta->'auditor_checklist',
        'risk_control_matrix', dm.meta->'risk_control_matrix'
    ) AS meta
FROM docmeta dm
INNER JOIN time_range_query trq
ON dm.id = trq.id
INNER JOIN title_query tq
ON dm.id = tq.id
WHERE regulator IN ({regulator})
ORDER BY TO_DATE(dm.meta->>'date', 'DD-MM-YYYY') DESC, dm.meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

rcm_search_context_date = """
WITH time_range_query AS (
    SELECT id
    FROM docmeta
    WHERE
      CASE
        WHEN (meta->>'date') ~ '^[0-9]{{2}}-[0-9]{{2}}-[0-9]{{4}}$' THEN
          to_date(meta->>'date', 'DD-MM-YYYY')
        ELSE
          NULL
      END IS NOT NULL
      AND to_date(meta->>'date', 'DD-MM-YYYY') >= to_date('{from_date}', 'DD-MM-YYYY')
      AND to_date(meta->>'date', 'DD-MM-YYYY') <= to_date('{to_date}', 'DD-MM-YYYY')
      AND regulator IN ({regulator})
      AND (
          (meta->'risk_control_matrix' IS NOT NULL
           AND meta->'risk_control_matrix' != 'null'::jsonb
           AND meta->'risk_control_matrix' != '{{}}'::jsonb
           AND meta->'risk_control_matrix' != '[]'::jsonb)
          OR (meta->'auditor_checklist' IS NOT NULL
           AND meta->'auditor_checklist' != 'null'::jsonb
           AND meta->'auditor_checklist' != '{{}}'::jsonb
           AND meta->'auditor_checklist' != '[]'::jsonb)
          OR meta->>'status' = 'rcm_processing'
          OR meta->>'status' = 'checklist_processing'
      )
),
context_query AS (
    SELECT id
    FROM docmeta
    WHERE meta->>'id' IN ({ids})
    AND regulator IN ({regulator})
    AND (
        (meta->'risk_control_matrix' IS NOT NULL
         AND meta->'risk_control_matrix' != 'null'::jsonb
         AND meta->'risk_control_matrix' != '{{}}'::jsonb
         AND meta->'risk_control_matrix' != '[]'::jsonb)
        OR (meta->'auditor_checklist' IS NOT NULL
         AND meta->'auditor_checklist' != 'null'::jsonb
         AND meta->'auditor_checklist' != '{{}}'::jsonb
         AND meta->'auditor_checklist' != '[]'::jsonb)
        OR meta->>'status' = 'rcm_processing'
        OR meta->>'status' = 'checklist_processing'
    )
)
SELECT
    (SELECT COUNT(*)
     FROM time_range_query trq
     INNER JOIN context_query cq
     ON trq.id = cq.id) AS total_count,
    dm.id,
    dm.regulator,
    jsonb_build_object(
        'table_circular_number', dm.meta->>'table_circular_number',
        'circular_number', dm.meta->>'circular_number',
        'subject', dm.meta->>'subject',
        'rcm_name', dm.meta->>'rcm_name',
        'individual_rcm_name', dm.meta->>'individual_rcm_name',
        'date', dm.meta->>'date',
        'regulator_document_type', dm.meta->>'regulator_document_type',
        'status', dm.meta->>'status',
        'document_uploader', dm.meta->>'document_uploader',
        'checklist_timestamp', dm.meta->>'checklist_timestamp',
        'rcm_creation_date', dm.meta->>'rcm_creation_date',
        'batch_id', dm.meta->'batch_id',
        'batch_rcm_names', dm.meta->'batch_rcm_names',
        'batch_timestamps', dm.meta->'batch_timestamps',
        'upload_type', dm.meta->>'upload_type',
        'auditor_checklist', dm.meta->'auditor_checklist',
        'risk_control_matrix', dm.meta->'risk_control_matrix'
    ) AS meta
FROM docmeta dm
INNER JOIN time_range_query trq
ON dm.id = trq.id
INNER JOIN context_query cq
ON dm.id = cq.id
WHERE regulator IN ({regulator})
ORDER BY TO_DATE(dm.meta->>'date', 'DD-MM-YYYY') DESC, dm.meta->>'rcm_creation_date' DESC
LIMIT :limit OFFSET :offset;
"""

upload_status_query = """
SELECT * FROM docupload ORDER BY sr_no DESC;
"""

# Optimized query to fetch upload status only for specific document IDs
upload_status_by_ids_query = """
SELECT * FROM docupload
WHERE meta->>'id' = ANY(:doc_ids)
ORDER BY sr_no DESC;
"""

class LLMDocumentBrowseHandler:
    """Class for handling Browse Documents."""

    def __init__(self: "LLMDocumentBrowseHandler", cfg: Dynaconf) -> None:
        """Initialize the LLMDocumentBrowseHandler.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.

        Returns
        -------
        None

        """
        try:
            self.cfg = cfg
            self.domain = cfg.get("DOMAIN", "")
            self.text_db = relationaldb_handler(config=cfg)
            if not cfg["DISABLE_VECTOR_DB"]:
                self.embedding_model = embedding_handler(config=cfg)
                self.vector_db = vectordb_handler(
                    config=cfg, embedding=self.embedding_model,
                )
            else:
                self.embedding_model = None
                self.vector_db = None
        except Exception as e:
            error_message = f"An error occurred during initialization: {e}"
            raise Exception(error_message) from e

    # ========== Regular document search methods ==========

    def search_by_type(self:"LLMDocumentBrowseHandler", data, doc_type: str, regulator: str) -> list:
        """Search documents by document type."""
        try:
            query = search_by_type_query.format(doc_type=doc_type, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            return self._enrich_with_batch_details(documents)
        except Exception as e:
            error_message = f"An error occurred during search by type: {e}"
            raise Exception(error_message) from e
        finally:
            try:
                del query
                del result
                del documents
            except Exception:
                pass

    def search_by_topic(self:"LLMDocumentBrowseHandler", data, topic: str, regulator: str) -> list:
        """Search documents by topic."""
        try:
            query = search_by_topic_query.format(topic=topic, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            return self._enrich_with_batch_details(documents)
        except Exception as e:
            error_message = f"An error occurred during search by topic: {e}"
            raise Exception(error_message) from e
        finally:
            try:
                del query
                del result
                del documents
            except Exception:
                pass

    def get_paginated_results(self, query, page_number=1, page_size=50):
        """Fetch paginated results from the database."""
        offset = (page_number - 1) * page_size
        result = self.text_db.execute_query(query=query, params={"limit": page_size, "offset": offset})
        return result

    def search_by_date_circular_number(self, data, circular_number, from_date, to_date, regulator):
        """Search by circular number and date range."""
        try:
            query = search_date_circular_number.format(
                circular_number=circular_number, from_date=from_date, to_date=to_date, regulator=regulator
            )
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            return self._enrich_with_batch_details(mapped_results)
        except Exception as e:
            error_message = f"An error occurred during search by date and circular number: {e}"
            raise Exception(error_message) from e
        finally:
            try:
                del query
                del results
                del mapped_results
            except Exception:
                pass

    def search_by_date_title(self, data, title, from_date, to_date, regulator):
        """Search by title and date range."""
        try:
            query = search_title_date.format(
                title=title, from_date=from_date, to_date=to_date, regulator=regulator
            )
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            return self._enrich_with_batch_details(mapped_results)
        except Exception as e:
            error_message = f"An error occurred during search by date and title: {e}"
            raise Exception(error_message) from e
        finally:
            try:
                del query
                del results
                del mapped_results
            except Exception:
                pass

    def search_by_title(self:"LLMDocumentBrowseHandler", data, title: str, regulator: str) -> list:
        """Search documents by title."""
        try:
            query = search_by_title_query.format(title=title, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            return self._enrich_with_batch_details(mapped_results)
        except Exception as e:
            error_message = f"An error occurred during search by title: {e}"
            raise Exception(error_message) from e
        finally:
            try:
                del query
                del results
                del mapped_results
            except Exception:
                pass

    def search_by_circular(self:"LLMDocumentBrowseHandler", data, circular_number: str, regulator: str) -> list:
        """Search documents by circular number."""
        try:
            query = search_by_circular_query.format(circular_number=circular_number, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            return self._enrich_with_batch_details(mapped_results)
        except Exception as e:
            raise Exception(f"An error occurred during search by circular: {e}")
        finally:
            try:
                del query
                del results
                del mapped_results
            except Exception:
                pass

    def search_in_time_range(self:"LLMDocumentBrowseHandler", data, from_date: str, to_date: str, regulator: str) -> list:
        """Search documents within a specified time range."""
        try:
            query = search_in_time_range_query.format(from_date=from_date, to_date=to_date, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            return self._enrich_with_batch_details(documents)
        except Exception as e:
            error_message = f"An error occurred during the time range search:{e}"
            raise Exception(error_message) from e
        finally:
            try:
                del query
                del result
            except Exception:
                pass

    def search_by_context(self: "LLMDocumentBrowseHandler", data,
                      search_string: str,
                      regulator: str) -> list:
        """Search documents by context."""
        try:
            regulator_list = [reg.strip().strip("'") for reg in regulator.split(',')]
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model, regulator_list)
            result = self.vector_db.query_similarity_search_with_score(
                search_string, k=50, browse=True)
            serialized_result = []
            id_counts = {}

            for document, score in result:
                serialized_document = {
                    "metadata": document.metadata,
                    "score": score,
                }
                serialized_result.append(serialized_document)
                doc_id = document.metadata["id"].split("-")[0]
                id_counts[doc_id] = id_counts.get(doc_id, 0) + 1

            processed_ids = set()
            unique_ids = []
            for doc in sorted(serialized_result,
                            key=lambda x: (id_counts[x["metadata"]["id"].split("-")[0]],
                                            x["score"]),
                            reverse=True):
                doc_id = doc["metadata"]["id"].split("-")[0]
                if doc_id not in processed_ids:
                    processed_ids.add(doc_id)
                    unique_ids.append("'" + doc_id + "'")
            unique_ids_string = ", ".join(unique_ids)
            query = search_by_context_query.format(
                ids=unique_ids_string,
                regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            return self._enrich_with_batch_details(documents)

        except Exception as e:
            error_message = f"An error occurred during the search by context: {e}"
            raise RuntimeError(error_message) from e
        finally:
            try:
                del result
                del serialized_result
                del unique_ids
                del unique_ids_string
                del query
            except Exception:
                pass

    def search_by_context_date(self: "LLMDocumentBrowseHandler", data,
                      search_string: str, from_date, to_date,
                      regulator: str) -> list:
        """Search by context and date range."""
        try:
            regulator_list = [reg.strip().strip("'") for reg in regulator.split(',')]
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model, regulator_list)
            result = self.vector_db.query_similarity_search_with_score(
                search_string, k=50, browse=True)
            serialized_result = []
            id_counts = {}

            for document, score in result:
                serialized_document = {
                    "metadata": document.metadata,
                    "score": score,
                }
                serialized_result.append(serialized_document)
                doc_id = document.metadata["id"].split("-")[0]
                id_counts[doc_id] = id_counts.get(doc_id, 0) + 1

            processed_ids = set()
            unique_ids = []
            for doc in sorted(serialized_result,
                            key=lambda x: (id_counts[x["metadata"]["id"].split("-")[0]],
                                            x["score"]),
                            reverse=True):
                doc_id = doc["metadata"]["id"].split("-")[0]
                if doc_id not in processed_ids:
                    processed_ids.add(doc_id)
                    unique_ids.append("'" + doc_id + "'")
            unique_ids_string = ", ".join(unique_ids)

            query = search_context_date.format(
                ids=unique_ids_string, from_date=from_date, to_date=to_date,
                regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            return self._enrich_with_batch_details(documents)

        except Exception as e:
            error_message = f"An error occurred during the search by context and date: {e}"
            raise RuntimeError(error_message) from e
        finally:
            try:
                del result
                del serialized_result
                del unique_ids
                del unique_ids_string
                del query
            except Exception:
                pass

    # ========== RCM document search methods ==========

    def get_rcm_documents(self, data, regulator: str) -> list:
        """Retrieve documents that have RCM/checklist data.
        Returns individual documents AND virtual batch entries.
        """
        query = rcm_all_documents.format(regulator=regulator)
        page_number = data["currentPage"]
        page_size = data["pageSize"]
        result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)

        return_dict = [dict(row) for row in result]

        # Optimization: Only fetch upload status for documents in this result set
        doc_ids = [entry['id'] for entry in return_dict]
        status_dict = self.get_upload_status(doc_ids=doc_ids)

        # Add upload status (only if not already present from database)
        for entry in return_dict:
            if entry['id'] in status_dict:
                if 'status' not in entry['meta'] or entry['meta']['status'] not in ('rcm_processing', 'checklist_processing'):
                    entry['meta']['status'] = status_dict[entry['id']]

        # Add checklist and RCM status (flags are computed in SQL, this is fallback)
        return_dict = self._add_checklist_and_rcm_status(return_dict)

        # Filter: documents with RCM OR checklist or processing status
        return_dict = [
            entry for entry in return_dict
            if entry.get('meta', {}).get('rcm_status') is True
            or entry.get('meta', {}).get('rcm_status') == 'processing'
            or entry.get('meta', {}).get('status') == 'rcm_processing'
            or entry.get('meta', {}).get('status') == 'checklist_processing'
            or entry.get('meta', {}).get('checklist_status') is True
            or (
                entry.get('meta', {}).get('upload_type') == 'user_batch'
                and entry.get('meta', {}).get('batch_id') is not None
            )
        ]

        # Add PDF URLs
        return_dict = self._add_pdf_urls(return_dict)

        # Enrich with batch details
        return_dict = self._enrich_with_batch_details(return_dict)

        # Create virtual batch entries for all batches
        batch_entries = self._create_batch_entries(return_dict, regulator)

        # Merge individual documents + batch entries, sorted
        # Keep BOTH individual documents AND batch entries
        combined_results = return_dict + batch_entries
        combined_results.sort(
            key=lambda x: (
                x.get('meta', {}).get('date', ''),
                x.get('meta', {}).get('rcm_creation_date') or x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
            ),
            reverse=True
        )

        return self._remove_risk_control_matrix(combined_results)

    def rcm_search_by_type(self, data, doc_type: str, regulator: str) -> list:
        """Search RCM documents by document type."""
        try:
            query = rcm_search_by_type_query.format(doc_type=doc_type, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            documents = self._enrich_with_batch_details(documents)

            batch_entries = self._create_batch_entries(documents, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = documents + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('rcm_creation_date') or x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)
        except Exception as e:
            error_message = f"An error occurred during RCM search by type: {e}"
            raise Exception(error_message) from e

    def rcm_search_by_topic(self, data, topic: str, regulator: str) -> list:
        """Search RCM documents by topic."""
        try:
            query = rcm_search_by_topic_query.format(topic=topic, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            documents = self._enrich_with_batch_details(documents)

            batch_entries = self._create_batch_entries(documents, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = documents + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('rcm_creation_date') or x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)
        except Exception as e:
            error_message = f"An error occurred during RCM search by topic: {e}"
            raise Exception(error_message) from e

    def rcm_search_by_title(self, data, title: str, regulator: str) -> list:
        """Search RCM documents by title."""
        try:
            query = rcm_search_by_title_query.format(title=title, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            mapped_results = self._enrich_with_batch_details(mapped_results)

            batch_entries = self._create_batch_entries(mapped_results, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = mapped_results + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)
        except Exception as e:
            error_message = f"An error occurred during RCM search by title: {e}"
            raise Exception(error_message) from e

    def rcm_search_by_circular(self, data, circular_number: str, regulator: str) -> list:
        """Search RCM documents by circular number."""
        try:
            query = rcm_search_by_circular_query.format(circular_number=circular_number, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            mapped_results = self._enrich_with_batch_details(mapped_results)

            batch_entries = self._create_batch_entries(mapped_results, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = mapped_results + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)
        except Exception as e:
            raise Exception(f"An error occurred during RCM search by circular: {e}")

    def rcm_search_in_time_range(self, data, from_date: str, to_date: str, regulator: str) -> list:
        """Search RCM documents within a specified time range."""
        try:
            query = rcm_search_in_time_range_query.format(from_date=from_date, to_date=to_date, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            documents = self._enrich_with_batch_details(documents)

            batch_entries = self._create_batch_entries(documents, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = documents + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('rcm_creation_date') or x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)
        except Exception as e:
            error_message = f"An error occurred during RCM time range search: {e}"
            raise Exception(error_message) from e

    def rcm_search_by_context(self, data, search_string: str, regulator: str) -> list:
        """Search RCM documents by context."""
        try:
            regulator_list = [reg.strip().strip("'") for reg in regulator.split(',')]
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model, regulator_list)
            result = self.vector_db.query_similarity_search_with_score(search_string, k=50, browse=True)
            serialized_result = []
            id_counts = {}

            for document, score in result:
                serialized_document = {
                    "metadata": document.metadata,
                    "score": score,
                }
                serialized_result.append(serialized_document)
                doc_id = document.metadata["id"].split("-")[0]
                id_counts[doc_id] = id_counts.get(doc_id, 0) + 1

            processed_ids = set()
            unique_ids = []
            for doc in sorted(serialized_result,
                            key=lambda x: (id_counts[x["metadata"]["id"].split("-")[0]], x["score"]),
                            reverse=True):
                doc_id = doc["metadata"]["id"].split("-")[0]
                if doc_id not in processed_ids:
                    processed_ids.add(doc_id)
                    unique_ids.append("'" + doc_id + "'")
            unique_ids_string = ", ".join(unique_ids)
            query = rcm_search_by_context_query.format(ids=unique_ids_string, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            documents = self._enrich_with_batch_details(documents)

            batch_entries = self._create_batch_entries(documents, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = documents + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('rcm_creation_date') or x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)

        except Exception as e:
            error_message = f"An error occurred during RCM search by context: {e}"
            raise RuntimeError(error_message) from e

    def rcm_search_by_date_circular_number(self, data, circular_number, from_date, to_date, regulator):
        """Search RCM documents by circular number and date range."""
        try:
            query = rcm_search_date_circular_number.format(
                circular_number=circular_number, from_date=from_date, to_date=to_date, regulator=regulator
            )
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            mapped_results = self._enrich_with_batch_details(mapped_results)

            batch_entries = self._create_batch_entries(mapped_results, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = mapped_results + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)
        except Exception as e:
            error_message = f"An error occurred during RCM search by date and circular number: {e}"
            raise Exception(error_message) from e

    def rcm_search_by_date_title(self, data, title, from_date, to_date, regulator):
        """Search RCM documents by title and date range."""
        try:
            query = rcm_search_title_date.format(title=title, from_date=from_date, to_date=to_date, regulator=regulator)
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            results = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            mapped_results = [dict(row) for row in results]
            mapped_results = self._add_checklist_and_rcm_status(mapped_results)
            mapped_results = self._add_pdf_urls(mapped_results)
            mapped_results = self._enrich_with_batch_details(mapped_results)

            batch_entries = self._create_batch_entries(mapped_results, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = mapped_results + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)
        except Exception as e:
            error_message = f"An error occurred during RCM search by date and title: {e}"
            raise Exception(error_message) from e

    def rcm_search_by_context_date(self, data, search_string, from_date, to_date, regulator):
        """Search RCM documents by context and date range."""
        try:
            regulator_list = [reg.strip().strip("'") for reg in regulator.split(',')]
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model, regulator_list)
            result = self.vector_db.query_similarity_search_with_score(search_string, k=50, browse=True)
            serialized_result = []
            id_counts = {}

            for document, score in result:
                serialized_document = {
                    "metadata": document.metadata,
                    "score": score,
                }
                serialized_result.append(serialized_document)
                doc_id = document.metadata["id"].split("-")[0]
                id_counts[doc_id] = id_counts.get(doc_id, 0) + 1

            processed_ids = set()
            unique_ids = []
            for doc in sorted(serialized_result,
                            key=lambda x: (id_counts[x["metadata"]["id"].split("-")[0]], x["score"]),
                            reverse=True):
                doc_id = doc["metadata"]["id"].split("-")[0]
                if doc_id not in processed_ids:
                    processed_ids.add(doc_id)
                    unique_ids.append("'" + doc_id + "'")
            unique_ids_string = ", ".join(unique_ids)

            query = rcm_search_context_date.format(
                ids=unique_ids_string, from_date=from_date, to_date=to_date, regulator=regulator
            )
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)
            documents = [dict(row) for row in result]
            documents = self._add_checklist_and_rcm_status(documents)
            documents = self._add_pdf_urls(documents)
            documents = self._enrich_with_batch_details(documents)

            batch_entries = self._create_batch_entries(documents, regulator)

            # Keep BOTH individual documents AND batch entries
            combined_results = documents + batch_entries
            combined_results.sort(
                key=lambda x: (
                    x.get('meta', {}).get('date', ''),
                    x.get('meta', {}).get('rcm_creation_date') or x.get('meta', {}).get('consolidation_timestamp') or x.get('meta', {}).get('checklist_timestamp', '')
                ),
                reverse=True
            )
            return self._remove_risk_control_matrix(combined_results)

        except Exception as e:
            error_message = f"An error occurred during RCM search by context and date: {e}"
            raise RuntimeError(error_message) from e

    # ========== Common methods ==========

    def all_documents(self: "LLMDocumentBrowseHandler", data, regulator: str) -> list:
        """Retrieve all documents for the specified regulator."""
        try:
            query = all_documents.format(regulator=str(regulator))
            page_number = data["currentPage"]
            page_size = data["pageSize"]
            result = self.get_paginated_results(query, page_number=page_number, page_size=page_size)

            return_dict = [dict(row) for row in result]

            # Optimization: Only fetch upload status for documents in this result set
            doc_ids = [entry['id'] for entry in return_dict]
            status_dict = self.get_upload_status(doc_ids=doc_ids)

            # Add upload status (only if not already present or not a processing status)
            for entry in return_dict:
                if entry['id'] in status_dict:
                    if 'status' not in entry['meta'] or entry['meta']['status'] not in ('rcm_processing', 'checklist_processing'):
                        entry['meta']['status'] = status_dict[entry['id']]

            # Add checklist and RCM status (flags are computed in SQL, this is fallback)
            return_dict = self._add_checklist_and_rcm_status(return_dict)

            # Add PDF URLs
            return_dict = self._add_pdf_urls(return_dict)

            # Enrich with batch details
            return_dict = self._enrich_with_batch_details(return_dict)

            return return_dict
        except Exception as e:
            print("-----------------------",e,flush=True)
            raise Exception(f"An error occurred while retrieving all documents: {e}")
        finally:
            try:
                del query
                del result
                del status_dict
                del return_dict
            except Exception:
                pass

    def get_upload_status(self: "LLMDocumentBrowseHandler", doc_ids: list = None) -> dict:
        """Get upload status for documents. Optimized to fetch only for specific IDs if provided."""
        try:
            if doc_ids and len(doc_ids) > 0:
                # Optimized: Only fetch status for the documents we actually need
                result = self.text_db.execute_query(
                    upload_status_by_ids_query,
                    params={"doc_ids": doc_ids}
                )
            else:
                # Fallback: fetch all (use sparingly)
                result = self.text_db.execute_query(upload_status_query)

            status_dict = {}
            for entry in result:
                pdf_id = entry['meta'].get('id')
                status = entry['status']
                status_dict[pdf_id] = status
            return status_dict
        except Exception as e:
            raise Exception(f"An error occurred during upload status retrieval: {e}")
        finally:
            try:
                del result
                del status_dict
            except Exception:
                pass

    def get_batch_documents(self, batch_id: str, regulator: str = None) -> dict:
        """Get all documents in a specific batch."""
        try:
            if regulator:
                query = batch_documents_query.format(regulator=regulator)
            else:
                query = batch_documents_query.replace("AND regulator IN ({regulator})", "")
            result = self.text_db.execute_query(query=query, params={"batch_id": batch_id})

            documents = []
            rcm_name = None
            rcm_creation_date = None

            for row in result:
                doc = dict(row)
                meta = doc.get('meta', {})

                # Get rcm_name and rcm_creation_date from parallel arrays based on batch_id index
                if rcm_name is None:
                    batch_id_list = meta.get('batch_id', [])
                    batch_rcm_names = meta.get('batch_rcm_names', [])
                    batch_timestamps = meta.get('batch_timestamps', [])

                    if isinstance(batch_id_list, str):
                        batch_id_list = [batch_id_list]

                    if isinstance(batch_id_list, list) and batch_id in batch_id_list:
                        batch_index = batch_id_list.index(batch_id)

                        if isinstance(batch_rcm_names, list) and batch_index < len(batch_rcm_names):
                            extracted_name = batch_rcm_names[batch_index]
                            if extracted_name is not None and extracted_name != "":
                                rcm_name = extracted_name

                        if isinstance(batch_timestamps, list) and batch_index < len(batch_timestamps):
                            extracted_timestamp = batch_timestamps[batch_index]
                            if extracted_timestamp is not None and extracted_timestamp != "":
                                rcm_creation_date = extracted_timestamp

                    # Fallback to backward compatibility fields
                    if rcm_name is None:
                        rcm_name = meta.get('rcm_name')
                    if rcm_creation_date is None:
                        rcm_creation_date = meta.get('rcm_creation_date')

                # Create PDF URL
                doc_id = meta.get('id')
                if doc_id:
                    domain = self.domain.rstrip('/')
                    pdf_url = f"{domain}/pdf/{doc_id}"
                else:
                    pdf_url = None

                documents.append({
                    "id": doc_id,
                    "subject": meta.get('subject'),
                    "date": meta.get('date'),
                    "uploader": meta.get('document_uploader'),
                    "timestamp": meta.get('checklist_timestamp'),
                    "file_index": meta.get('file_index', 0),
                    "pdf_url": pdf_url,
                    "status": meta.get('status'),
                    "rcm_status": meta.get('rcm_status')
                })

            total_files = len(result)

            return {
                "batch_id": batch_id,
                "rcm_name": rcm_name,
                "rcm_creation_date": rcm_creation_date,
                "total_files": total_files,
                "documents": documents
            }

        except Exception as e:
            error_message = f"An error occurred while retrieving batch documents: {e}"
            raise Exception(error_message) from e

    # ========== Enrichment / utility methods ==========

    def _add_checklist_and_rcm_status(self, documents: list) -> list:
        """Add checklist_status and rcm_status to document metadata if not already present."""
        for entry in documents:
            meta = entry.get('meta', {})

            # Only add checklist_status if not already present (from SQL query)
            if 'checklist_status' not in meta:
                auditor_checklist = meta.get('auditor_checklist')
                meta['checklist_status'] = bool(
                    auditor_checklist is not None and
                    auditor_checklist != 'null' and
                    auditor_checklist != {} and
                    auditor_checklist != []
                )

            # Only add rcm_status if not already present (from SQL query or database)
            if 'rcm_status' not in meta:
                risk_control_matrix = meta.get('risk_control_matrix')
                meta['rcm_status'] = bool(
                    risk_control_matrix is not None and
                    risk_control_matrix != 'null' and
                    risk_control_matrix != {} and
                    risk_control_matrix != []
                )
            elif meta['rcm_status'] == 'processing':
                # Preserve "processing" status as-is (don't convert to boolean)
                pass

        return documents

    @staticmethod
    def _is_rcm_ready(meta: dict) -> bool:
        """Return True only when metadata clearly indicates an RCM exists."""
        rcm_status = meta.get('rcm_status')
        if rcm_status is True:
            return True
        if isinstance(rcm_status, str) and rcm_status.lower() == 'true':
            return True

        risk_control_matrix = meta.get('risk_control_matrix')
        return bool(
            risk_control_matrix is not None and
            risk_control_matrix != 'null' and
            risk_control_matrix != {} and
            risk_control_matrix != []
        )

    @staticmethod
    def _is_processing_status(status) -> bool:
        if status is None:
            return False
        return str(status).lower() in {
            'rcm_processing',
            'processing',
            'in_progress',
            'checklist_processing'
        }

    def _add_pdf_urls(self, documents: list) -> list:
        """Add PDF URLs to document metadata."""
        domain = self.domain.rstrip('/')
        for entry in documents:
            doc_id = entry.get('id')
            if doc_id:
                entry['meta']['pdf_url'] = f"{domain}/pdf/{doc_id}"
            else:
                entry['meta']['pdf_url'] = None

        return documents

    def _remove_risk_control_matrix(self, documents: list) -> list:
        """Remove raw risk_control_matrix payload and normalize total_count."""
        normalized_total_count = len(documents)
        for entry in documents:
            meta = entry.get('meta', {})
            if isinstance(meta, dict):
                meta.pop('risk_control_matrix', None)
            # Keep total_count aligned with the actual response payload size
            # (documents + virtual batch entries) to avoid UI pagination drift.
            entry['total_count'] = normalized_total_count
        return documents

    def _enrich_with_batch_details(self, documents: list) -> list:
        """Enrich documents with batch details if they have a batch_id."""
        # Optimization: Collect all unique batch_ids first, then fetch in bulk
        batch_ids_to_fetch = set()
        batch_regulator_map = {}

        for entry in documents:
            meta = entry.get('meta', {})
            # Browse API should return metadata-only; exclude raw checklist payload.
            meta.pop('auditor_checklist', None)
            batch_id = meta.get('batch_id')

            if batch_id:
                regulator_raw = entry.get('regulator')
                regulator = f"'{regulator_raw}'" if regulator_raw else None

                # Normalize to list
                if isinstance(batch_id, str):
                    batch_ids = [batch_id]
                elif isinstance(batch_id, list):
                    batch_ids = batch_id
                else:
                    batch_ids = []

                for bid in batch_ids:
                    batch_ids_to_fetch.add(bid)
                    batch_regulator_map[bid] = regulator

        # Fetch all batch details in one go (cache them)
        batch_details_cache = {}
        for bid in batch_ids_to_fetch:
            try:
                regulator = batch_regulator_map.get(bid)
                batch_details_cache[bid] = self.get_batch_documents(bid, regulator)
            except Exception as e:
                print(f"Error fetching batch details for batch_id {bid}: {e}", flush=True)
                batch_details_cache[bid] = None

        # Now enrich documents using the cache
        for entry in documents:
            meta = entry.get('meta', {})
            batch_id = meta.get('batch_id')
            upload_type = meta.get('upload_type')

            if batch_id:
                try:
                    # Normalize to list
                    if isinstance(batch_id, str):
                        batch_ids = [batch_id]
                    elif isinstance(batch_id, list):
                        batch_ids = batch_id
                    else:
                        batch_ids = []

                    # For standalone documents, only fetch details for the FIRST batch
                    if upload_type == 'user_single' and len(batch_ids) > 0:
                        meta['batch_details'] = batch_details_cache.get(batch_ids[0])
                    else:
                        # For batch documents or other cases, fetch all batch details
                        batch_details_list = []
                        for bid in batch_ids:
                            batch_detail = batch_details_cache.get(bid)
                            if batch_detail is not None:
                                batch_details_list.append(batch_detail)

                        if len(batch_details_list) == 1:
                            meta['batch_details'] = batch_details_list[0]
                        elif len(batch_details_list) > 1:
                            meta['batch_details'] = batch_details_list
                        else:
                            meta['batch_details'] = None

                    # Update top-level rcm_name and rcm_creation_date to reflect the MOST RECENT (last) batch
                    if len(batch_ids) > 0:
                        batch_rcm_names = meta.get('batch_rcm_names', [])
                        batch_timestamps = meta.get('batch_timestamps', [])

                        try:
                            last_batch_index = len(batch_ids) - 1

                            if isinstance(batch_rcm_names, list) and last_batch_index < len(batch_rcm_names):
                                new_rcm_name = batch_rcm_names[last_batch_index]
                                if new_rcm_name is not None and new_rcm_name != "":
                                    meta['rcm_name'] = new_rcm_name

                            if isinstance(batch_timestamps, list) and last_batch_index < len(batch_timestamps):
                                new_timestamp = batch_timestamps[last_batch_index]
                                if new_timestamp is not None and new_timestamp != "":
                                    meta['rcm_creation_date'] = new_timestamp
                        except Exception as e:
                            print(f"Error updating top-level rcm metadata for last batch: {e}", flush=True)

                except Exception as e:
                    print(f"Error processing batch details: {e}", flush=True)
                    meta['batch_details'] = None

        return documents

    def _create_batch_entries(self, documents: list, regulator: str) -> list:
        """Create virtual batch entries for batches with 2+ documents."""
        batch_entries = []
        batch_map = {}

        # Group documents by batch_id
        for doc in documents:
            meta = doc.get('meta', {})
            batch_id_raw = meta.get('batch_id')

            if batch_id_raw:
                batch_ids = []
                if isinstance(batch_id_raw, str):
                    batch_ids = [batch_id_raw]
                elif isinstance(batch_id_raw, list):
                    batch_ids = batch_id_raw

                for batch_id in batch_ids:
                    if batch_id not in batch_map:
                        batch_map[batch_id] = []
                    batch_map[batch_id].append(doc)

        # Optimization: Check if batch_details is already cached in documents
        # If _enrich_with_batch_details was called first, we can reuse the cached data
        batch_details_cache = {}
        for doc in documents:
            meta = doc.get('meta', {})
            batch_detail = meta.get('batch_details')
            batch_id_raw = meta.get('batch_id')

            if batch_detail and batch_id_raw:
                if isinstance(batch_detail, list):
                    # Multiple batch details
                    batch_ids = batch_id_raw if isinstance(batch_id_raw, list) else [batch_id_raw]
                    for i, bid in enumerate(batch_ids):
                        if i < len(batch_detail):
                            batch_details_cache[bid] = batch_detail[i]
                elif isinstance(batch_detail, dict):
                    # Single batch detail
                    batch_id = batch_detail.get('batch_id')
                    if batch_id:
                        batch_details_cache[batch_id] = batch_detail

        def _parse_batch_timestamp(value: str) -> datetime:
            if not value:
                return datetime.min
            for fmt in ("%d-%m-%Y %H:%M:%S", "%d-%m-%Y"):
                try:
                    return datetime.strptime(value, fmt)
                except (ValueError, TypeError):
                    continue
            return datetime.min

        deduped_entries = {}

        # Create virtual batch entries only for batches with 2+ documents.
        for batch_id, batch_docs in batch_map.items():
            representative_doc = batch_docs[0]
            rep_meta = representative_doc.get('meta', {})

            # Try to use cached batch_details first
            if batch_id in batch_details_cache:
                batch_details = batch_details_cache[batch_id]
            else:
                try:
                    batch_details = self.get_batch_documents(batch_id, regulator)
                    batch_details_cache[batch_id] = batch_details
                except Exception as e:
                    print(f"Error fetching batch details for batch_id {batch_id}: {e}", flush=True)
                    continue

            # Get the actual total_files from batch_details (authoritative source)
            total_files = batch_details.get('total_files', len(batch_docs))

            # Do not create a synthetic batch row for single-file uploads.
            if total_files <= 1:
                continue

            rcm_name = batch_details.get('rcm_name')
            rcm_creation_date = batch_details.get('rcm_creation_date')

            # Check if ALL documents in the batch have RCM generated
            all_rcms_ready = True
            any_rcm_processing = False
            batch_status = rep_meta.get('status', 'completed')

            status_docs = batch_details.get('documents') or batch_docs
            for batch_doc in status_docs:
                doc_meta = batch_doc.get('meta', batch_doc)

                if not self._is_rcm_ready(doc_meta):
                    all_rcms_ready = False
                if self._is_processing_status(doc_meta.get('status')):
                    any_rcm_processing = True

            if any_rcm_processing or not all_rcms_ready:
                batch_rcm_status = False
                batch_status = 'rcm_processing'
            else:
                batch_rcm_status = True
                batch_status = 'completed'

            if not all_rcms_ready:
                rcm_name = None

            batch_entry = {
                'id': f"batch_{batch_id}",
                'regulator': representative_doc.get('regulator'),
                'meta': {
                    'table_circular_number': rep_meta.get('table_circular_number'),
                    'circular_number': rep_meta.get('circular_number'),
                    'subject': rcm_name or f"Batch ({batch_id})",
                    'rcm_name': rcm_name,
                    'date': rep_meta.get('date'),
                    'regulator_document_type': rep_meta.get('regulator_document_type'),
                    'status': batch_status,
                    'document_uploader': rep_meta.get('document_uploader'),
                    'checklist_timestamp': rep_meta.get('checklist_timestamp'),
                    'rcm_creation_date': rcm_creation_date,
                    'batch_id': batch_id,
                    'upload_type': 'user_batch',
                    'checklist_status': rep_meta.get('checklist_status'),
                    'rcm_status': batch_rcm_status,
                    'entry_type': 'batch',
                    'batch_details': batch_details,
                    'total_files': batch_details.get('total_files', len(batch_docs))
                },
                'total_count': representative_doc.get('total_count')
            }

            # Dedupe only when two batch_ids represent the exact same document set.
            # Keep the one with latest rcm_creation_date/checklist_timestamp.
            doc_ids = sorted(
                doc.get("id")
                for doc in batch_details.get("documents", [])
                if isinstance(doc, dict) and doc.get("id")
            )
            if doc_ids:
                dedupe_key = tuple(doc_ids)
            else:
                fallback_ids = sorted(
                    doc.get("id")
                    for doc in batch_docs
                    if isinstance(doc, dict) and doc.get("id")
                )
                dedupe_key = tuple(fallback_ids) if fallback_ids else ("batch_id", batch_id)

            existing_entry = deduped_entries.get(dedupe_key)
            if not existing_entry:
                deduped_entries[dedupe_key] = batch_entry
                continue

            existing_ts = _parse_batch_timestamp(
                existing_entry.get("meta", {}).get("rcm_creation_date")
                or existing_entry.get("meta", {}).get("checklist_timestamp")
            )
            current_ts = _parse_batch_timestamp(
                batch_entry.get("meta", {}).get("rcm_creation_date")
                or batch_entry.get("meta", {}).get("checklist_timestamp")
            )

            if current_ts >= existing_ts:
                deduped_entries[dedupe_key] = batch_entry

        batch_entries = list(deduped_entries.values())

        return batch_entries
