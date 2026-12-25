CREATE TABLE IF NOT EXISTS file_links (
    link_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    file_id INT NOT NULL,
    link_uuid CHAR(36) NOT NULL UNIQUE,
    one_time TINYINT(1) NOT NULL DEFAULT 0,
    expires_at TIMESTAMP NULL DEFAULT NULL,
    download_count INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    used_at TIMESTAMP NULL DEFAULT NULL,
    KEY file_links_file_idx (file_id),
    KEY file_links_expires_at_idx (expires_at),
    CONSTRAINT file_links_file_fk FOREIGN KEY (file_id) REFERENCES user_files(file_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
