CREATE TABLE IF NOT EXISTS vacancies (
    vacancy_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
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
    KEY vacancies_archived_created_idx (vacancy_is_archived, vacancy_created_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

INSERT INTO permission (permission_name) VALUES
    ('vacancy:read'), ('vacancy:write'), ('vacancy:update'), ('vacancy:delete'), ('vacancy:archive')
ON DUPLICATE KEY UPDATE permission_name = VALUES(permission_name);

-- Vacancy roles retain read access; write operations are granted to Administrator and Moderator.
INSERT INTO role_permission (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM roles r CROSS JOIN permission p
WHERE r.role_name IN ('Administrator', 'Moderator')
  AND p.permission_name IN ('vacancy:write', 'vacancy:update', 'vacancy:delete', 'vacancy:archive')
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id);

INSERT INTO role_permission (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM roles r CROSS JOIN permission p
WHERE r.role_name IN ('Administrator', 'Moderator', 'User')
  AND p.permission_name = 'vacancy:read'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id);
