/* ============================================================
   ScoutIQ — database.sql (SQL Server / T-SQL version)
   Run this in SSMS against your database.
   Same structure as the demo:
   1. Drop existing tables
   2. Create tables
   3. Insert seed data (minimum 5 rows per table)
   ============================================================ */

USE vgg2354;

/* Step 1: Drop existing tables and triggers if they exist */
IF OBJECT_ID('trg_audit_salary_update',    'TR') IS NOT NULL DROP TRIGGER trg_audit_salary_update;
IF OBJECT_ID('trg_assert_salary_cut_limit','TR') IS NOT NULL DROP TRIGGER trg_assert_salary_cut_limit;
IF OBJECT_ID('trg_audit_player_delete',    'TR') IS NOT NULL DROP TRIGGER trg_audit_player_delete;

IF OBJECT_ID('Endorsement_Deal',      'U') IS NOT NULL DROP TABLE Endorsement_Deal;
IF OBJECT_ID('Professional_Contract', 'U') IS NOT NULL DROP TABLE Professional_Contract;
IF OBJECT_ID('Contract',              'U') IS NOT NULL DROP TABLE Contract;
IF OBJECT_ID('Scouting_Evaluations',  'U') IS NOT NULL DROP TABLE Scouting_Evaluations;
IF OBJECT_ID('Performance',           'U') IS NOT NULL DROP TABLE Performance;
IF OBJECT_ID('Sponsor',               'U') IS NOT NULL DROP TABLE Sponsor;
IF OBJECT_ID('Team',                  'U') IS NOT NULL DROP TABLE Team;
IF OBJECT_ID('Scout',                 'U') IS NOT NULL DROP TABLE Scout;
IF OBJECT_ID('Player',                'U') IS NOT NULL DROP TABLE Player;
IF OBJECT_ID('AuditLog',              'U') IS NOT NULL DROP TABLE AuditLog;

/* Step 2: Create tables */

CREATE TABLE AuditLog (
    LogID      INT IDENTITY(1,1) PRIMARY KEY,
    ActionType NVARCHAR(50),
    TableName  NVARCHAR(50),
    RecordID   INT,
    Details    NVARCHAR(MAX),
    CreatedAt  DATETIME DEFAULT GETDATE()
);

CREATE TABLE Player (
    PlayerID     INT IDENTITY(1,1) PRIMARY KEY,
    PlayerName   NVARCHAR(100) NOT NULL,
    Nationality  NVARCHAR(50),
    Position     NVARCHAR(50),
    PlayingStyle NVARCHAR(50),
    DateOfBirth  DATE
);

CREATE TABLE Performance (
    PlayerID      INT NOT NULL,
    MetricType    NVARCHAR(50) NOT NULL,
    MetricValue   FLOAT NOT NULL CHECK (MetricValue >= 0),
    MetricDate    DATE NOT NULL,
    MinutesPlayed INT CHECK (MinutesPlayed >= 0),
    PRIMARY KEY (PlayerID, MetricType, MetricDate),
    CONSTRAINT fk_perf_player FOREIGN KEY (PlayerID) REFERENCES Player(PlayerID) ON DELETE CASCADE
);

CREATE TABLE Scout (
    Scout_ID        INT IDENTITY(1,1) PRIMARY KEY,
    Name            NVARCHAR(255) NOT NULL,
    Email           NVARCHAR(255) NOT NULL UNIQUE,
    Organization    NVARCHAR(255),
    ExperienceYears INT CHECK (ExperienceYears >= 0)
);

CREATE TABLE Scouting_Evaluations (
    Report_ID       INT IDENTITY(1,1) PRIMARY KEY,
    ReportDate      DATE NOT NULL,
    OverallRating   INT NOT NULL CHECK (OverallRating BETWEEN 0 AND 100),
    PassingRating   INT CHECK (PassingRating BETWEEN 0 AND 100),
    DribblingRating INT CHECK (DribblingRating BETWEEN 0 AND 100),
    VisionRating    INT CHECK (VisionRating BETWEEN 0 AND 100),
    DefensiveRating INT CHECK (DefensiveRating BETWEEN 0 AND 100),
    Strengths       NVARCHAR(MAX),
    Weaknesses      NVARCHAR(MAX),
    PlayerID        INT NOT NULL,
    Scout_ID        INT NOT NULL,
    CONSTRAINT fk_eval_player FOREIGN KEY (PlayerID) REFERENCES Player(PlayerID) ON DELETE CASCADE,
    CONSTRAINT fk_eval_scout  FOREIGN KEY (Scout_ID) REFERENCES Scout(Scout_ID)
);

CREATE TABLE Team (
    Team_ID  INT IDENTITY(1,1) PRIMARY KEY,
    TeamName NVARCHAR(255) NOT NULL UNIQUE,
    City     NVARCHAR(255),
    League   NVARCHAR(255)
);

CREATE TABLE Contract (
    Contract_ID INT IDENTITY(1,1) PRIMARY KEY,
    StartDate   DATE NOT NULL,
    EndDate     DATE NOT NULL,
    TotalValue  DECIMAL(15,2) NOT NULL CHECK (TotalValue >= 0),
    PlayerID    INT NOT NULL,
    CONSTRAINT fk_contract_player FOREIGN KEY (PlayerID) REFERENCES Player(PlayerID) ON DELETE CASCADE,
    CHECK (EndDate > StartDate)
);

CREATE TABLE Professional_Contract (
    Contract_ID INT NOT NULL PRIMARY KEY,
    Team_ID     INT NOT NULL,
    Salary      DECIMAL(15,2) NOT NULL CHECK (Salary >= 0),
    Bonus       DECIMAL(15,2) CHECK (Bonus >= 0),
    Incentive   DECIMAL(15,2) CHECK (Incentive >= 0),
    CONSTRAINT fk_pc_contract FOREIGN KEY (Contract_ID) REFERENCES Contract(Contract_ID) ON DELETE CASCADE,
    CONSTRAINT fk_pc_team     FOREIGN KEY (Team_ID)     REFERENCES Team(Team_ID)
);

CREATE TABLE Sponsor (
    Sponsor_ID  INT IDENTITY(1,1) PRIMARY KEY,
    SponsorName NVARCHAR(255) NOT NULL,
    Category    NVARCHAR(100),
    Email       NVARCHAR(255) NOT NULL UNIQUE
);

CREATE TABLE Endorsement_Deal (
    Contract_ID      INT NOT NULL PRIMARY KEY,
    RoyaltyRate      FLOAT NOT NULL CHECK (RoyaltyRate >= 0 AND RoyaltyRate <= 100),
    MediaObligations NVARCHAR(MAX),
    Sponsor_ID       INT NOT NULL,
    CONSTRAINT fk_ed_contract FOREIGN KEY (Contract_ID) REFERENCES Contract(Contract_ID) ON DELETE CASCADE,
    CONSTRAINT fk_ed_sponsor  FOREIGN KEY (Sponsor_ID)  REFERENCES Sponsor(Sponsor_ID)
);

/* ── Triggers (T-SQL syntax) ──────────────────────────────────────────────── */

/* Trigger 1: Audit log — fires AFTER DELETE on Player
   Uses the 'deleted' virtual table to capture player details
   before ON DELETE CASCADE removes all child rows */
GO
CREATE TRIGGER trg_audit_player_delete
ON Player
AFTER DELETE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO AuditLog (ActionType, TableName, RecordID, Details)
    SELECT
        'DELETE', 'Player', d.PlayerID,
        CONCAT('Removed: ', d.PlayerName,
               ' | Position: ',    COALESCE(d.Position,    '-'),
               ' | Nationality: ', COALESCE(d.Nationality, '-'))
    FROM deleted d;
END;
GO

/* Trigger 2: SQL ASSERTION equivalent
   Blocks salary cuts greater than 50% in a single UPDATE
   Uses RAISERROR + ROLLBACK to enforce the business rule */
CREATE TRIGGER trg_assert_salary_cut_limit
ON Professional_Contract
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1 FROM inserted i
        JOIN deleted d ON i.Contract_ID = d.Contract_ID
        WHERE i.Salary < d.Salary * 0.5
    )
    BEGIN
        RAISERROR('ASSERTION VIOLATED: Salary reduction cannot exceed 50%% in a single update.', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END
END;
GO

/* Trigger 3: Audit log — fires AFTER salary UPDATE
   Records old and new salary to AuditLog */
CREATE TRIGGER trg_audit_salary_update
ON Professional_Contract
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(Salary)
    BEGIN
        INSERT INTO AuditLog (ActionType, TableName, RecordID, Details)
        SELECT
            'UPDATE', 'Professional_Contract', i.Contract_ID,
            CONCAT('Salary changed: EUR ', FORMAT(d.Salary, 'N2'),
                   ' to EUR ',             FORMAT(i.Salary, 'N2'))
        FROM inserted i
        JOIN deleted d ON i.Contract_ID = d.Contract_ID
        WHERE i.Salary != d.Salary;
    END
END;
GO

/* ── Step 3: Insert seed data (minimum 5 rows per table) ─────────────────── */

INSERT INTO Player (PlayerName, Nationality, Position, PlayingStyle, DateOfBirth) VALUES
    ('Lionel Messi',       'Argentina',   'Forward',    'Creative',   '1987-06-24'),
    ('Cristiano Ronaldo',  'Portugal',    'Forward',    'Powerful',   '1985-02-05'),
    ('Neymar Jr',          'Brazil',      'Forward',    'Skillful',   '1992-02-05'),
    ('Kevin De Bruyne',    'Belgium',     'Midfielder', 'Playmaker',  '1991-06-28'),
    ('Virgil van Dijk',    'Netherlands', 'Defender',   'Strong',     '1991-07-08'),
    ('Kylian Mbappe',      'France',      'Forward',    'Speedy',     '1998-12-20'),
    ('Robert Lewandowski', 'Poland',      'Forward',    'Clinical',   '1988-08-21'),
    ('Sergio Ramos',       'Spain',       'Defender',   'Aggressive', '1986-03-30'),
    ('Mohamed Salah',      'Egypt',       'Forward',    'Dynamic',    '1992-06-15'),
    ('Eden Hazard',        'Belgium',     'Forward',    'Creative',   '1991-01-07');

INSERT INTO Scout (Name, Email, Organization, ExperienceYears) VALUES
    ('Piet de Visser',    'pietdevisser@chelsea.com',    'Chelsea',     25),
    ('Juni Calafat',      'junicalafat@real.com',        'Real Madrid',  5),
    ('Steve Walsh',       'stevewalsh@everton.com',      'Leicester',   10),
    ('Chris Robinson',    'chrisrobinson@liverpool.com', 'Southampton', 15),
    ('Waldemar de Brito', 'waldemar@everton.com',        'Santos FC',   20);

INSERT INTO Performance (PlayerID, MetricType, MetricValue, MetricDate, MinutesPlayed) VALUES
    (1, 'Goal',               1,    '2023-03-01', 90),
    (2, 'Goal',               2,    '2023-03-01', 90),
    (3, 'Assist',             1,    '2023-03-01', 85),
    (4, 'Tackle',             4,    '2023-03-01', 90),
    (5, 'PassCompletionRate', 88.5, '2023-03-01', 90),
    (6, 'Goal',               2,    '2023-03-01', 85),
    (7, 'Assist',             1,    '2023-03-01', 90),
    (8, 'Tackle',             5,    '2023-03-01', 90),
    (9, 'Goal',               1,    '2023-03-01', 85),
    (10,'Assist',             2,    '2023-03-01', 90);

INSERT INTO Scouting_Evaluations
    (ReportDate, OverallRating, PassingRating, DribblingRating, VisionRating, DefensiveRating, Strengths, Weaknesses, PlayerID, Scout_ID)
VALUES
    ('2023-05-01', 95, 92, 96, 94, 60, 'Excellent dribbling and vision',       'Low defensive work rate',         1, 1),
    ('2023-05-02', 93, 88, 90, 85, 70, 'Strong finishing and positioning',      'Limited playmaking',              2, 2),
    ('2023-05-03', 91, 85, 94, 90, 65, 'Creative attacker with flair',          'Injury concerns',                 3, 3),
    ('2023-05-04', 94, 95, 88, 96, 80, 'Elite playmaker with vision',           'Moderate pace',                   4, 4),
    ('2023-05-05', 92, 80, 70, 78, 95, 'Strong defender and leader',            'Limited attacking contribution',  5, 5),
    ('2023-06-01', 89, 82, 85, 80, 55, 'Explosive pace and finishing',          'Needs defensive discipline',      6, 1),
    ('2023-06-02', 91, 78, 72, 76, 62, 'Clinical finisher',                    'Limited creativity',              7, 2),
    ('2023-06-03', 88, 75, 65, 72, 91, 'Commanding aerial presence',            'Slow on the turn',                8, 3),
    ('2023-06-04', 92, 83, 87, 84, 58, 'Relentless pressing and goals',         'Needs to improve set pieces',     9, 4),
    ('2023-06-05', 82, 79, 84, 81, 49, 'Silky dribbler',                       'Injury-prone recent seasons',    10, 5);

INSERT INTO Team (TeamName, City, League) VALUES
    ('Manchester United',   'Manchester', 'Premier League'),
    ('Real Madrid',         'Madrid',     'La Liga'),
    ('Bayern Munich',       'Munich',     'Bundesliga'),
    ('Paris Saint-Germain', 'Paris',      'Ligue 1'),
    ('Juventus',            'Turin',      'Serie A');

INSERT INTO Sponsor (SponsorName, Category, Email) VALUES
    ('Nike',       'Apparel',       'partnerships@nike.com'),
    ('Red Bull',   'Energy Drinks', 'sports.marketing@redbull.com'),
    ('Gatorade',   'Nutrition',     'sponsorship@gatorade.com'),
    ('Mastercard', 'Finance',       'global.deals@mastercard.com'),
    ('Adidas',     'Apparel',       'sponsorship@adidas.com');

INSERT INTO Contract (StartDate, EndDate, TotalValue, PlayerID) VALUES
    ('2024-01-01', '2027-01-01', 60000000.00, 1),
    ('2024-06-01', '2025-06-01',  1200000.00, 2),
    ('2024-01-01', '2026-01-01',   500000.00, 3),
    ('2024-01-01', '2027-01-01', 45000000.00, 4),
    ('2024-01-01', '2026-01-01', 35000000.00, 5),
    ('2024-06-01', '2026-06-01',  8000000.00, 6),
    ('2024-01-01', '2025-01-01',  3000000.00, 7),
    ('2024-01-01', '2026-01-01',  5000000.00, 9);

INSERT INTO Professional_Contract (Contract_ID, Team_ID, Salary, Bonus, Incentive) VALUES
    (1, 4, 50000000.00, 5000000.00, 5000000.00),
    (2, 2,  1000000.00,  100000.00,  100000.00),
    (3, 3,   450000.00,   25000.00,   25000.00),
    (4, 1, 40000000.00, 3000000.00, 2000000.00),
    (5, 3, 30000000.00, 2500000.00, 2500000.00);

INSERT INTO Endorsement_Deal (Contract_ID, RoyaltyRate, MediaObligations, Sponsor_ID) VALUES
    (2, 0.10, '3 TV commercials and monthly social media posts',  1),
    (3, 0.05, 'Promotional event appearance twice a year',        2),
    (6, 0.08, '2 commercials per quarter and brand ambassador',   1),
    (7, 0.06, 'Monthly social media post and product testing',    3),
    (8, 0.12, 'Annual campaign shoot and 4 TV commercials',       5);
