CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'user'
);

CREATE TABLE IF NOT EXISTS cycles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(255) NOT NULL,
    code VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS muscles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(255) NOT NULL,
    code VARCHAR(50) NOT NULL,
    cycle_id INT,
    FOREIGN KEY (cycle_id) REFERENCES cycles(id)
);

CREATE TABLE IF NOT EXISTS exercices (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(255) NOT NULL,
    code VARCHAR(50) NOT NULL,
    muscle_id INT,
    FOREIGN KEY (muscle_id) REFERENCES muscles(id)
);

CREATE TABLE IF NOT EXISTS performances (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    exercice_id INT,
    date_perf DATE NOT NULL,
    series INT NOT NULL,
    reps INT NOT NULL,
    poids FLOAT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (exercice_id) REFERENCES exercices(id)
);

-- Insertion de l'administrateur par défaut (mot de passe: admin)
-- Le hash de "admin" généré avec pbkdf2:sha256
INSERT INTO users (username, password_hash, role) VALUES 
('admin', 'scrypt:32768:8:1$uHkY8F6B9zGj3T7q$a90c5f7608e08d13264b971a17277259f939e6022e37452d3a129d380c85c29b9f71c46ffb7e41d8e1c6b5e156ab67dbaf9e1c28c89b275cf56c07ab23c6f4f2', 'admin');

-- Insertion de données de base
INSERT INTO cycles (nom, code) VALUES ('Prise de masse Hiver 2025', 'PDM_H25'), ('Sèche Printemps 2026', 'SEC_P26');

INSERT INTO muscles (nom, code, cycle_id) VALUES 
('Pectoraux', 'PEC', 1), 
('Dorsaux', 'DOR', 1), 
('Trapèzes', 'TRAP', 1), 
('Quadriceps', 'QUAD', 1),
('Ischios', 'ISCH', 1),
('Fessiers', 'FES', 1),
('Mollets', 'MOL', 1),
('Abdominaux', 'ABS', 2), 
('Cardio', 'CAR', 2), 
('Biceps', 'BIC', 1), 
('Triceps', 'TRI', 1),
('Epaules', 'EPA', 1);

-- Ajustement des ID des muscles pour les exercices de base
-- PEC=1, DOR=2, TRAP=3, QUAD=4, ISCH=5, FES=6, MOL=7, ABS=8, CAR=9, BIC=10, TRI=11, EPA=12
INSERT INTO exercices (nom, code, muscle_id) VALUES
('Développé couché', 'DC', 1), ('Écartés poulie', 'EP', 1),
('Tirage vertical', 'TV', 2), ('Rowing', 'RW', 2),
('Squat', 'SQ', 4), ('Presse', 'PR', 4), ('Leg Curl', 'LC', 5);
