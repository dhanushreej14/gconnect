CREATE DATABASE IF NOT EXISTS gconnect CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE gconnect;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  is_admin TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_profiles (
  user_id INT PRIMARY KEY,
  state VARCHAR(60) NOT NULL,
  education_level VARCHAR(30) NOT NULL,
  course VARCHAR(120) NOT NULL,
  institution VARCHAR(160) NOT NULL,
  family_income DECIMAL(12,2) NOT NULL,           -- annual, INR
  interests TEXT NULL,                            -- optional free text, improves recommendations
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS opportunities (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  type ENUM('Exam','Scholarship','Scheme') NOT NULL,
  organization VARCHAR(160) NOT NULL,
  description TEXT NOT NULL,
  deadline DATE NULL,
  official_url VARCHAR(500) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- One row per allowed value. Several rows of the same criterion mean "any of these".
-- criterion: state | education_level | course | max_income. No row for a criterion = no restriction.
CREATE TABLE IF NOT EXISTS eligibility_criteria (
  id INT AUTO_INCREMENT PRIMARY KEY,
  opportunity_id INT NOT NULL,
  criterion ENUM('state','education_level','course','max_income') NOT NULL,
  value VARCHAR(120) NOT NULL,
  FOREIGN KEY (opportunity_id) REFERENCES opportunities(id) ON DELETE CASCADE,
  INDEX (opportunity_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS applications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  opportunity_id INT NOT NULL,
  status ENUM('saved','applied') NOT NULL DEFAULT 'saved',
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uniq_user_opp (user_id, opportunity_id),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (opportunity_id) REFERENCES opportunities(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- SAMPLE DATA: summaries and criteria are simplified for demonstration.
-- Always verify against the official notice before relying on them.
INSERT INTO opportunities (id,title,type,organization,description,deadline,official_url) VALUES
(1,'National Scholarship Portal (NSP) Scholarships','Scholarship','Government of India',
 'One-stop portal for central and state scholarship schemes for school, diploma, undergraduate and postgraduate students, including pre-matric, post-matric and merit-cum-means schemes. Each scheme has its own income limit and rules, so read its guidelines.',NULL,'https://scholarships.gov.in/'),
(2,'Central Sector Scheme of Scholarships for College and University Students','Scholarship','Department of Higher Education, Ministry of Education',
 'Merit-based scholarship for undergraduate students from families with limited income, based on Class 12 board performance, to help meet day-to-day expenses while studying at college or university.',NULL,'https://scholarships.gov.in/'),
(3,'INSPIRE Scholarship for Higher Education (SHE)','Scholarship','Department of Science and Technology',
 'Scholarship and mentorship for high-performing students pursuing basic and natural science courses such as physics, chemistry, mathematics and biology at undergraduate and integrated postgraduate level.',NULL,'https://www.online-inspire.gov.in/'),
(4,'Common University Entrance Test (CUET-UG)','Exam','National Testing Agency',
 'National entrance test for admission to undergraduate programmes in central universities and many participating state, private and deemed universities, taken after Class 12.',NULL,'https://cuet.nta.nic.in/'),
(5,'UPSC Civil Services Examination','Exam','Union Public Service Commission',
 'Competitive examination for recruitment to the IAS, IPS, IFS and other central civil services. Graduates of any discipline can apply, subject to age and attempt limits in the official notification.',NULL,'https://upsc.gov.in/'),
(6,'SSC Combined Graduate Level (CGL) Examination','Exam','Staff Selection Commission',
 'Examination for Group B and Group C posts in central government ministries, departments and organisations. Graduates from any discipline can apply, subject to the notification.',NULL,'https://ssc.gov.in/');

INSERT INTO eligibility_criteria (opportunity_id,criterion,value) VALUES
(1,'education_level','Class 12'),(1,'education_level','Diploma'),(1,'education_level','Undergraduate'),(1,'education_level','Postgraduate'),
(2,'education_level','Undergraduate'),(2,'max_income','450000'),
(3,'education_level','Undergraduate'),(3,'course','Science'),(3,'course','B.Sc'),(3,'course','Physics'),(3,'course','Chemistry'),(3,'course','Mathematics'),(3,'course','Biology'),
(4,'education_level','Class 12'),
(5,'education_level','Undergraduate'),(5,'education_level','Postgraduate'),(5,'education_level','PhD'),
(6,'education_level','Undergraduate'),(6,'education_level','Postgraduate'),(6,'education_level','PhD');
