-- Provided schema and routines (trimmed of DELIMITER specifics for convenience)
CREATE DATABASE IF NOT EXISTS Olympics_DB;
USE Olympics_DB;

CREATE TABLE IF NOT EXISTS Country (
    Country_ID INT PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Region VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS Olympic_Game (
    Game_ID INT PRIMARY KEY,
    Year INT,
    Season VARCHAR(20),
    Host_City VARCHAR(100),
    Opening_Date DATE,
    Closing_Date DATE,
    Country_ID INT,
    FOREIGN KEY (Country_ID) REFERENCES Country(Country_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Sport (
    Sport_ID INT PRIMARY KEY,
    Name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS Event_Location (
    Location_ID INT PRIMARY KEY,
    Venue_Name VARCHAR(100) NOT NULL,
    City VARCHAR(100),
    State VARCHAR(100),
    Capacity INT
);

CREATE TABLE IF NOT EXISTS Athlete (
    Athlete_ID INT PRIMARY KEY,
    First_Name VARCHAR(100) NOT NULL,
    Middle_Name VARCHAR(100),
    Last_Name VARCHAR(100) NOT NULL,
    Gender VARCHAR(10),
    DOB DATE,
    Height FLOAT,
    Weight FLOAT,
    Country_ID INT,
    FOREIGN KEY (Country_ID) REFERENCES Country(Country_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Official (
    Official_ID INT PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Role VARCHAR(60),
    Nationality VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS Event (
    Event_ID INT PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Sport_ID INT,
    Game_ID INT,
    Location_ID INT,
    FOREIGN KEY (Sport_ID) REFERENCES Sport(Sport_ID) ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (Game_ID) REFERENCES Olympic_Game(Game_ID) ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (Location_ID) REFERENCES Event_Location(Location_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Participation (
    Athlete_ID INT,
    Event_ID INT,
    PRIMARY KEY (Athlete_ID, Event_ID),
    FOREIGN KEY (Athlete_ID) REFERENCES Athlete(Athlete_ID) ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (Event_ID) REFERENCES Event(Event_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Athlete_Nationality (
    Athlete_ID INT,
    Nationality VARCHAR(100),
    PRIMARY KEY (Athlete_ID, Nationality),
    FOREIGN KEY (Athlete_ID) REFERENCES Athlete(Athlete_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Event_Officials (
    Event_ID INT,
    Official_ID INT,
    PRIMARY KEY (Event_ID, Official_ID),
    FOREIGN KEY (Event_ID) REFERENCES Event(Event_ID) ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (Official_ID) REFERENCES Official(Official_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Result (
    Result_ID INT PRIMARY KEY,
    Event_ID INT,
    Medal VARCHAR(40),
    Athlete_ID INT,
    FOREIGN KEY (Event_ID) REFERENCES Event(Event_ID) ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (Athlete_ID) REFERENCES Athlete(Athlete_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Medal_Summary (
    Country_ID INT,
    Gold_Count INT DEFAULT 0,
    Silver_Count INT DEFAULT 0,
    Bronze_Count INT DEFAULT 0,
    Total_Count INT DEFAULT 0,
    Last_Updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Country_ID),
    FOREIGN KEY (Country_ID) REFERENCES Country(Country_ID) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_athlete_country ON Athlete(Country_ID);
CREATE INDEX IF NOT EXISTS idx_result_event ON Result(Event_ID);
CREATE INDEX IF NOT EXISTS idx_participation_event ON Participation(Event_ID);
CREATE INDEX IF NOT EXISTS idx_game_year ON Olympic_Game(Year);

-- NOTE: Triggers/procedures are implemented in the Python app where DELIMITER blocks are problematic in a single-file run.
