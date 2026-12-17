-- Run each labelled query with clinisight selected as the active database.
-- For trial_search, unset variables act as NULL. To try a filtered search:
-- SET @search_term = 'asthma', @phase = NULL, @status = NULL, @sponsor = NULL;
-- Set @phase to 'Missing phase' to select records with no reported phase.

-- name: overview_statistics
SELECT COUNT(*) AS total_studies,
       COUNT(CASE WHEN status = 'Completed' THEN 1 END) AS completed_studies,
       COUNT(CASE WHEN status = 'Recruiting' THEN 1 END) AS recruiting_studies,
       SUM(enrollment) AS total_recorded_enrollment
FROM trials;

-- name: phase_distribution
SELECT COALESCE(phase, 'Missing phase') AS phase, COUNT(*) AS study_count
FROM trials
GROUP BY COALESCE(phase, 'Missing phase')
ORDER BY study_count DESC, phase;

-- name: status_distribution
SELECT status, COUNT(*) AS study_count
FROM trials
GROUP BY status
ORDER BY study_count DESC, status;

-- name: trial_search
-- Aggregate every condition first. EXISTS tests for a match without narrowing the list.
SELECT /*+ SET_VAR(group_concat_max_len = 65536) */
       t.trial_id, t.title, condition_lists.conditions, t.phase, t.status,
       t.study_type, s.sponsor_name, t.enrollment, t.start_date, t.completion_date
FROM trials AS t
JOIN sponsors AS s ON s.sponsor_id = t.sponsor_id
LEFT JOIN (
    SELECT trial_id, GROUP_CONCAT(condition_name ORDER BY condition_name SEPARATOR ' | ') AS conditions
    FROM trial_conditions
    GROUP BY trial_id
) AS condition_lists ON condition_lists.trial_id = t.trial_id
WHERE (NULLIF(TRIM(@search_term), '') IS NULL
       OR LOCATE(TRIM(@search_term), t.title COLLATE utf8mb4_0900_as_ci) > 0
       OR EXISTS (
           SELECT 1
           FROM trial_conditions AS matching_condition
           WHERE matching_condition.trial_id = t.trial_id
             AND LOCATE(TRIM(@search_term), matching_condition.condition_name COLLATE utf8mb4_0900_as_ci) > 0
       ))
  AND (@phase IS NULL OR COALESCE(t.phase, 'Missing phase') = @phase)
  AND (@status IS NULL OR t.status = @status)
  AND (@sponsor IS NULL OR s.sponsor_name = @sponsor)
ORDER BY t.trial_id;

-- name: filter_options
SELECT DISTINCT 'phase' AS filter_name, COALESCE(phase, 'Missing phase') AS filter_value
FROM trials
UNION ALL
SELECT DISTINCT 'status', status FROM trials
UNION ALL
SELECT DISTINCT 'sponsor', s.sponsor_name
FROM sponsors AS s
JOIN trials AS t ON t.sponsor_id = s.sponsor_id
ORDER BY filter_name, filter_value;

-- name: top_conditions
-- The trial-condition primary key guarantees one row per study for each condition.
SELECT condition_name, COUNT(*) AS study_count
FROM trial_conditions
GROUP BY condition_name
ORDER BY study_count DESC, condition_name
LIMIT 10;

-- name: top_sponsors
SELECT s.sponsor_name, COUNT(*) AS study_count
FROM trials AS t
JOIN sponsors AS s ON s.sponsor_id = t.sponsor_id
GROUP BY s.sponsor_name
ORDER BY study_count DESC, s.sponsor_name
LIMIT 10;

-- name: studies_by_start_year
-- Counts describe the collected sample and include estimated start dates.
SELECT CAST(LEFT(start_date, 4) AS UNSIGNED) AS start_year,
       COUNT(*) AS study_count
FROM trials
WHERE start_date IS NOT NULL
GROUP BY start_year
ORDER BY start_year;

-- name: enrollment_by_phase
-- SUM and AVG use reported values, including explicit zeroes. NULLs are excluded.
SELECT COALESCE(phase, 'Missing phase') AS phase,
       SUM(enrollment) AS total_recorded_enrollment,
       AVG(enrollment) AS average_recorded_enrollment,
       COUNT(enrollment) AS studies_with_known_enrollment
FROM trials
GROUP BY COALESCE(phase, 'Missing phase')
ORDER BY phase;

-- name: sponsors_with_at_least_five_studies
SELECT s.sponsor_name, COUNT(*) AS study_count
FROM trials AS t
JOIN sponsors AS s ON s.sponsor_id = t.sponsor_id
GROUP BY s.sponsor_name
HAVING COUNT(*) >= 5
ORDER BY study_count DESC, s.sponsor_name;
