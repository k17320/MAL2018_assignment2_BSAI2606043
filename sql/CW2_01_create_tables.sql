USE [TrailAppDB4];
GO

/*------------------------------------------------------------------- 1. Create the CW2 schema */
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'CW2')
    EXEC('CREATE SCHEMA CW2');
GO

/* ------------------------------------------------------------------ 2. Drop the tables*/
IF OBJECT_ID('CW2.SavedTrail', 'U') IS NOT NULL DROP TABLE CW2.SavedTrail;
IF OBJECT_ID('CW2.UserPreferredActivity', 'U') IS NOT NULL DROP TABLE CW2.UserPreferredActivity;
IF OBJECT_ID('CW2.UserProfileLog1', 'U') IS NOT NULL DROP TABLE CW2.UserProfileLog1;
IF OBJECT_ID('CW2.UserProfile', 'U') IS NOT NULL DROP TABLE CW2.UserProfile;
IF OBJECT_ID('CW2.ActivityType', 'U') IS NOT NULL DROP TABLE CW2.ActivityType;
IF OBJECT_ID('CW2.Location', 'U') IS NOT NULL DROP TABLE CW2.Location;
IF OBJECT_ID('CW2.Role', 'U') IS NOT NULL DROP TABLE CW2.Role;
GO

/* ------------------------------------------------------------------ 3. Create table  */
CREATE TABLE CW2.Role (
    RoleID INT IDENTITY(1,1) NOT NULL,
    RoleName NVARCHAR(30) NOT NULL,
    CONSTRAINT PK_Role PRIMARY KEY (RoleID),
    CONSTRAINT UQ_Role_RoleName UNIQUE (RoleName)
);
GO

CREATE TABLE CW2.Location (
    LocationID INT IDENTITY(1,1) NOT NULL,
    City NVARCHAR(100) NOT NULL,
    Region NVARCHAR(100) NULL,
    Country NVARCHAR(100) NOT NULL,
    CONSTRAINT PK_Location PRIMARY KEY (LocationID),
    CONSTRAINT UQ_Location UNIQUE (City, Region, Country)
);
GO
 
CREATE TABLE CW2.ActivityType (
    ActivityTypeID INT IDENTITY(1,1) NOT NULL,
    ActivityName NVARCHAR(50) NOT NULL,
    CONSTRAINT PK_ActivityType PRIMARY KEY (ActivityTypeID),
    CONSTRAINT UQ_ActivityType_ActivityName UNIQUE (ActivityName)
);
GO
 
/* ------------------------------------------------------------------ 4. User Profile table   */
CREATE TABLE CW2.UserProfile (
    UserID INT IDENTITY(1,1) NOT NULL,
    Username NVARCHAR(50)  NOT NULL,
    Email NVARCHAR(254) NULL,
    FirstName NVARCHAR(50) NULL,
    LastName NVARCHAR(50) NULL,
    DateOfBirth DATE NULL,
    Bio NVARCHAR(500) NULL,
    ProfilePhotoURL NVARCHAR(500) NULL,
    CreatedDate DATETIME2(0) NOT NULL
        CONSTRAINT DF_UserProfile_CreatedDate DEFAULT (SYSDATETIME()),
    RoleID INT NOT NULL
        CONSTRAINT DF_UserProfile_RoleID DEFAULT (2),
    LocationID INT NULL,
    CONSTRAINT PK_UserProfile PRIMARY KEY (UserID),
    CONSTRAINT UQ_UserProfile_Username UNIQUE (Username),
    CONSTRAINT FK_UserProfile_Role FOREIGN KEY (RoleID)
        REFERENCES CW2.Role (RoleID),
    CONSTRAINT FK_UserProfile_Location FOREIGN KEY (LocationID)
        REFERENCES CW2.Location (LocationID),
    CONSTRAINT CK_UserProfile_Email
        CHECK (Email IS NULL OR Email LIKE '%_@_%._%')
);
GO
 
CREATE TABLE CW2.SavedTrail (
    UserID INT NOT NULL,
    TrailID INT NOT NULL,  
    SavedDate DATETIME2(0) NOT NULL
        CONSTRAINT DF_SavedTrail_SavedDate DEFAULT (GETDATE()),
    CONSTRAINT PK_SavedTrail PRIMARY KEY (UserID, TrailID),
    CONSTRAINT FK_SavedTrail_UserProfile FOREIGN KEY (UserID)
        REFERENCES CW2.UserProfile (UserID) ON DELETE CASCADE
);
GO
 
CREATE TABLE CW2.UserPreferredActivity (
    UserID INT NOT NULL,
    ActivityTypeID INT NOT NULL,
    CONSTRAINT PK_UserPreferredActivity PRIMARY KEY (UserID, ActivityTypeID),
    CONSTRAINT FK_UPA_UserProfile FOREIGN KEY (UserID)
        REFERENCES CW2.UserProfile (UserID) ON DELETE CASCADE,
    CONSTRAINT FK_UPA_ActivityType FOREIGN KEY (ActivityTypeID)
        REFERENCES CW2.ActivityType (ActivityTypeID)
);
GO
 
/* ------------------------------------------------------------------ 6.  log table */
CREATE TABLE CW2.UserProfileLog1 (
    LogID       INT IDENTITY(1,1) NOT NULL,
    UserID      INT NOT NULL,            -- the profile that was changed
    Action      NVARCHAR(10)  NOT NULL,   -- CREATE, UPDATE or DELETE action made
    PerformedBy INT NULL, 
    Username    NVARCHAR(50)  NOT NULL,
    Email       NVARCHAR(254) NULL,
    FirstName   NVARCHAR(50)  NULL,
    LastName    NVARCHAR(50)  NULL,
    DateOfBirth DATE NULL,
    RoleID      INT NULL,
    LocationID  INT NULL,
    LoggedAt    DATETIME2(0)  NOT NULL
        CONSTRAINT DF_UserProfileLog_LoggedAt DEFAULT (GETDATE()),
    CONSTRAINT PK_UserProfileLog PRIMARY KEY (LogID),
    CONSTRAINT CK_UserProfileLog_Action
        CHECK (Action IN ('CREATE', 'UPDATE', 'DELETE'))
);
GO
 
/* ------------------------------------------------------------------ all the 7 table */
SELECT TABLE_SCHEMA, TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'CW2'
ORDER BY TABLE_NAME;
GO
