CREATE TABLE IF NOT EXISTS cars (
    car_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    car_brand VARCHAR(100) NOT NULL,
    car_model VARCHAR(100) NOT NULL,
    car_year INT NOT NULL,
    car_color VARCHAR(50) DEFAULT NULL,
    car_price DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    car_mileage INT NOT NULL DEFAULT 0,
    car_description VARCHAR(500) DEFAULT NULL,
    car_is_available TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

INSERT INTO permission(permission_name) VALUES
    ('car:read'), ('car:write'), ('car:update'), ('car:delete')
ON DUPLICATE KEY UPDATE permission_name=VALUES(permission_name);

INSERT INTO role_permission(role_id,permission_id)
SELECT r.role_id,p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name IN ('Administrator','Moderator')
  AND p.permission_name IN ('car:read','car:write','car:update','car:delete')
ON DUPLICATE KEY UPDATE role_id=VALUES(role_id);

INSERT INTO role_permission(role_id,permission_id)
SELECT r.role_id,p.permission_id FROM roles r CROSS JOIN permission p
WHERE r.role_name='User' AND p.permission_name='car:read'
ON DUPLICATE KEY UPDATE role_id=VALUES(role_id);
