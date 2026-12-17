CREATE DATABASE IF NOT EXISTS clinisight
    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
USE clinisight;

CREATE TABLE IF NOT EXISTS sponsors (
    sponsor_id INT AUTO_INCREMENT PRIMARY KEY,
    sponsor_name VARCHAR(191) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS trials (
    trial_id VARCHAR(11) PRIMARY KEY,
    title TEXT NOT NULL,
    phase VARCHAR(32) NULL,
    status VARCHAR(64) NOT NULL,
    study_type VARCHAR(32) NULL,
    sponsor_id INT NOT NULL,
    enrollment INT UNSIGNED NULL,
    start_date VARCHAR(10) NULL,
    completion_date VARCHAR(10) NULL,
    CONSTRAINT fk_trials_sponsor FOREIGN KEY (sponsor_id) REFERENCES sponsors (sponsor_id),
    INDEX ix_trials_sponsor (sponsor_id),
    INDEX ix_trials_phase (phase),
    INDEX ix_trials_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

-- At four bytes per character, the composite key uses at most 764 bytes.
CREATE TABLE IF NOT EXISTS trial_conditions (
    trial_id VARCHAR(11) NOT NULL,
    condition_name VARCHAR(180) NOT NULL,
    PRIMARY KEY (trial_id, condition_name),
    CONSTRAINT fk_trial_conditions_trial FOREIGN KEY (trial_id) REFERENCES trials (trial_id),
    INDEX ix_trial_conditions_name (condition_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;
