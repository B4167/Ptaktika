-- Apply after the existing Ptaktika schema has been created.
-- This migration is repeatable; see the Python migration script for safe backfill
-- of any pre-existing vacancy rows before making owner non-null.
CREATE TABLE IF NOT EXISTS vacancies (
    vacancy_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    created_by_user_id BIGINT UNSIGNED NOT NULL,
    vacancy_title VARCHAR(255) NOT NULL,
    vacancy_description TEXT NOT NULL,
    vacancy_topic VARCHAR(100) NOT NULL,
    vacancy_salary_min DECIMAL(10,2) NULL,
    vacancy_salary_max DECIMAL(10,2) NULL,
    vacancy_location VARCHAR(255) NULL,
    vacancy_is_archived TINYINT(1) NOT NULL DEFAULT 0,
    vacancy_created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    vacancy_updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY vacancies_topic_idx (vacancy_topic),
    KEY vacancies_archived_created_idx (vacancy_is_archived, vacancy_created_at),
    KEY vacancies_created_by_idx (created_by_user_id),
    CONSTRAINT vacancies_created_by_user_fk
        FOREIGN KEY (created_by_user_id) REFERENCES users (user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vacancy_applications (
    application_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    vacancy_id INT NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY vacancy_applications_vacancy_user_unique (vacancy_id, user_id),
    KEY vacancy_applications_user_idx (user_id),
    CONSTRAINT vacancy_applications_vacancy_fk
        FOREIGN KEY (vacancy_id) REFERENCES vacancies (vacancy_id) ON DELETE CASCADE,
    CONSTRAINT vacancy_applications_user_fk
        FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO permission (permission_name) VALUES
    ('vacancy:read'), ('vacancy:write'), ('vacancy:update'),
    ('vacancy:delete'), ('vacancy:archive'), ('vacancy:apply')
ON DUPLICATE KEY UPDATE permission_name = VALUES(permission_name);

-- Every logged-in role may read and apply. Only Administrator/Moderator manage listings.
INSERT INTO role_permission (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name IN ('Administrator', 'Moderator')
  AND p.permission_name IN ('vacancy:read', 'vacancy:write', 'vacancy:update', 'vacancy:delete', 'vacancy:archive', 'vacancy:apply')
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id);

INSERT INTO role_permission (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name = 'User' AND p.permission_name IN ('vacancy:read', 'vacancy:apply')
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id);
