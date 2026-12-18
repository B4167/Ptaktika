-- Resume schema and vacancy application link.
CREATE TABLE IF NOT EXISTS resumes (
    resume_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    work_experience JSON NOT NULL,
    skills JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY resumes_user_unique (user_id),
    CONSTRAINT resumes_user_fk FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

ALTER TABLE vacancy_applications
    ADD COLUMN resume_id INT NOT NULL AFTER user_id,
    DROP INDEX vacancy_applications_vacancy_user_unique,
    ADD UNIQUE KEY vacancy_applications_vacancy_user_resume_unique (vacancy_id, user_id, resume_id),
    ADD KEY vacancy_applications_resume_idx (resume_id),
    ADD CONSTRAINT vacancy_applications_resume_fk FOREIGN KEY (resume_id) REFERENCES resumes (resume_id) ON DELETE CASCADE;

INSERT INTO permission (permission_name) VALUES
    ('resume:read'), ('resume:write'), ('resume:update'), ('resume:delete')
ON DUPLICATE KEY UPDATE permission_name = VALUES(permission_name);

INSERT INTO role_permission (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name IN ('Administrator', 'Moderator', 'User')
  AND p.permission_name IN ('resume:read', 'resume:write', 'resume:update', 'resume:delete')
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id);
