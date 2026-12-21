CREATE TABLE IF NOT EXISTS `groups` (
    group_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    group_name VARCHAR(255) NOT NULL,
    group_description TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS group_users (
    group_id INT NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (group_id, user_id),
    KEY group_users_user_idx (user_id),
    CONSTRAINT group_users_group_fk FOREIGN KEY (group_id) REFERENCES `groups`(group_id) ON DELETE CASCADE,
    CONSTRAINT group_users_user_fk FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO permission (permission_name) VALUES
    ('group:read'), ('group:write'), ('group:update'), ('group:delete'), ('group:members')
ON DUPLICATE KEY UPDATE permission_name = VALUES(permission_name);

INSERT INTO role_permission (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name IN ('Administrator', 'Moderator')
  AND p.permission_name IN ('group:read', 'group:write', 'group:update', 'group:delete', 'group:members')
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id);
INSERT INTO role_permission (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name = 'User' AND p.permission_name = 'group:read'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id);
