CREATE TABLE permission (
    permission_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    permission_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

CREATE TABLE role_permission (
    role_id INT NOT NULL,
    permission_id INT NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    CONSTRAINT role_permission_role_fk
        FOREIGN KEY (role_id) REFERENCES roles (role_id) ON DELETE CASCADE,
    CONSTRAINT role_permission_permission_fk
        FOREIGN KEY (permission_id) REFERENCES permission (permission_id) ON DELETE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

INSERT INTO permission (permission_name) VALUES
    ('user:read'), ('user:write'), ('user:update'), ('user:delete'),
    ('menu:read'), ('menu:write'), ('menu:update'), ('menu:delete'),
    ('role:read'), ('role:write'), ('role:update'), ('role:delete'),
    ('product:read'), ('product:write'), ('product:update'), ('product:delete'),
    ('cart:read'), ('cart:write'), ('cart:update'), ('cart:delete'),
    ('vacancy:read'), ('vacancy:write'), ('vacancy:update'), ('vacancy:delete'), ('vacancy:archive')
ON DUPLICATE KEY UPDATE permission_name = VALUES(permission_name);
