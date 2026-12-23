CREATE TABLE IF NOT EXISTS user_files (
    file_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY user_files_user_idx (user_id),
    CONSTRAINT user_files_user_fk FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO permission(permission_name) VALUES ('file:read'), ('file:write')
ON DUPLICATE KEY UPDATE permission_name=VALUES(permission_name);
INSERT INTO role_permission(role_id,permission_id)
SELECT r.role_id,p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name IN ('Administrator','Moderator','User') AND p.permission_name IN ('file:read','file:write')
ON DUPLICATE KEY UPDATE role_id=VALUES(role_id);
