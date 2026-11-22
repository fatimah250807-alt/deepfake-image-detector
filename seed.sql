-- Demo data for the live demonstration. DEMO ONLY - do not use in a real deployment.
-- Run AFTER schema.sql:  mysql -u root -p < seed.sql
--
-- Demo accounts (passwords are stored only as Werkzeug scrypt hashes):
--   Administrator : admin     / Admin12345
--   Demo user     : demo_user / Demo12345
--
-- To create an administrator with your own password instead, run:
--   python -m scripts.create_admin

USE deepfake_detector;

INSERT INTO users (username, email, password_hash, role, created_at) VALUES
('admin', 'admin@example.com',
 'scrypt:32768:8:1$9ifwsKlKJbRHXRZ6$ede004ffd0b044a9d9eeffec23bf06f65fe9cbf62afca8841744fc536d05659a63dad3baa5d570837e59765b800860808538787c21ad9f35f02efea7cf5a809f',
 'admin', NOW()),
('demo_user', 'demo_user@example.com',
 'scrypt:32768:8:1$aiPJnCkl7lPaxBxH$4a0d8b5fd0943af5596222f3291e4fd72ad08b9327550a37d3a9d6bbaf75b07fd33a33b7dd09ae2c95146e5b92d4afcfceecd57e1e650106588ac1dacbbe62a1',
 'user', NOW());

-- Three example scans for demo_user so History and the Dashboard are not empty.
-- image_path is NULL because no real image file exists for these rows;
-- the results page then shows "Image preview not available".
INSERT INTO scans (user_id, image_name, image_path, label, confidence, created_at)
SELECT user_id, 'beach_photo.jpg', NULL, 'Real', 94.20, NOW() - INTERVAL 2 DAY
FROM users WHERE username = 'demo_user';

INSERT INTO scans (user_id, image_name, image_path, label, confidence, created_at)
SELECT user_id, 'generated_face.png', NULL, 'Fake', 88.75, NOW() - INTERVAL 1 DAY
FROM users WHERE username = 'demo_user';

INSERT INTO scans (user_id, image_name, image_path, label, confidence, created_at)
SELECT user_id, 'blurry_selfie.jpg', NULL, 'Real', 55.40, NOW() - INTERVAL 3 HOUR
FROM users WHERE username = 'demo_user';
