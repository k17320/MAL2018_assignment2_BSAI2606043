USE [TrailAppDB4];
GO

/*-------------------------------------------------------------------  View */
CREATE OR ALTER VIEW CW2.vw_UserProfile
AS
SELECT
    u.UserID,
    u.Username,
    u.FirstName,
    u.LastName,
    u.Email,
    u.DateOfBirth,
    u.Bio,
    u.ProfilePhotoURL,
    u.CreatedDate,
    r.RoleName,
    l.City,
    l.Region,
    l.Country
FROM CW2.UserProfile AS u
 
INNER JOIN CW2.Role AS r
    ON u.RoleID = r.RoleID
 
LEFT JOIN CW2.Location AS l
    ON u.LocationID = l.LocationID;
GO

/*------------------------------------------------------------------- 2. CREATE a profile */
CREATE OR ALTER PROCEDURE CW2.CreateUserProfile
    @Username         NVARCHAR(50),
    @Email            NVARCHAR(254) = NULL,
    @FirstName        NVARCHAR(50)  = NULL,
    @LastName         NVARCHAR(50)  = NULL,
    @DateOfBirth      DATE          = NULL,
    @Bio              NVARCHAR(500) = NULL,
    @ProfilePhotoURL  NVARCHAR(500) = NULL,
    @RoleID           INT           = 2,      -- 2 = General User 
    @LocationID       INT           = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;   -- if anything fails, undo everything
 
    -- remove spaces between username
    SET @Username = LTRIM(RTRIM(@Username));
 
    --username required
    IF @Username IS NULL OR @Username = ''
    BEGIN
        THROW 50003, 'Username is required.', 1;
    END;
 
    -- username is unique
    IF EXISTS
    (
        SELECT 1
        FROM CW2.UserProfile
        WHERE Username = @Username
    )
    BEGIN
        THROW 50001, 'That username is already taken.', 1;
    END;
 
    DECLARE @NewUserID INT;
 
    BEGIN TRANSACTION;
 
        -- create user profile
        INSERT INTO CW2.UserProfile
        (
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            Bio,
            ProfilePhotoURL,
            RoleID,
            LocationID
        )
        VALUES
        (
            @Username,
            @Email,
            @FirstName,
            @LastName,
            @DateOfBirth,
            @Bio,
            @ProfilePhotoURL,
            @RoleID,
            @LocationID
        );
 
        -- get the new id
        SET @NewUserID = CAST(SCOPE_IDENTITY() AS INT);
 
        -- inert the action into log
        INSERT INTO CW2.UserProfileLog1
        (
            UserID,
            Action,
            PerformedBy,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        )
        SELECT
            UserID,
            'CREATE',
            @NewUserID,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        FROM CW2.UserProfile
        WHERE UserID = @NewUserID;
 
    COMMIT TRANSACTION;
 
    -- send the new ID
    SELECT @NewUserID AS NewUserID;
END;
GO

/*------------------------------------------------------------------- 3. Read a profile */
--  Get every profile (only administrators)
CREATE OR ALTER PROCEDURE CW2.GetAllUserProfiles
AS
BEGIN
    SET NOCOUNT ON;
 
    SELECT *
    FROM CW2.vw_UserProfile;
END;
GO
 
 
--  Get one profile
CREATE OR ALTER PROCEDURE CW2.GetUserProfile
    @UserID INT
AS
BEGIN
    SET NOCOUNT ON;
 
    -- the user must exist
    IF NOT EXISTS
    (
        SELECT 1
        FROM CW2.UserProfile
        WHERE UserID = @UserID
    )
    BEGIN
        THROW 50002, 'User not found.', 1;
    END;
    --else user not found
    SELECT *
    FROM CW2.vw_UserProfile
    WHERE UserID = @UserID;
END;
GO
 
 
-- Get the saved trails of one user 
CREATE OR ALTER PROCEDURE CW2.GetUserSavedTrails
    @UserID INT
AS
BEGIN
    SET NOCOUNT ON;
 
    IF NOT EXISTS
    (
        SELECT 1
        FROM CW2.UserProfile
        WHERE UserID = @UserID
    )
    BEGIN
        THROW 50002, 'User not found.', 1;
    END;
 
    SELECT
        TrailID,
        SavedDate
    FROM CW2.SavedTrail
    WHERE UserID = @UserID
    ORDER BY SavedDate DESC;
END;
GO
 
 
-- Get the preferred activities of one user
CREATE OR ALTER PROCEDURE CW2.GetUserPreferredActivities
    @UserID INT
AS
BEGIN
    SET NOCOUNT ON;
 
    IF NOT EXISTS
    (
        SELECT 1
        FROM CW2.UserProfile
        WHERE UserID = @UserID
    )
    BEGIN
        THROW 50002, 'User not found.', 1;
    END;
 
    SELECT
        a.ActivityTypeID,
        a.ActivityName
    FROM CW2.UserPreferredActivity AS upa
 
    INNER JOIN CW2.ActivityType AS a
        ON upa.ActivityTypeID = a.ActivityTypeID
 
    WHERE upa.UserID = @UserID
    ORDER BY a.ActivityName;
END;
GO
 
 
-- Find a profile by email
-- after Authenticator API accepts a login, to get the user id and role
-- Returns no rows if the email has no profile.
CREATE OR ALTER PROCEDURE CW2.GetUserByEmail
    @Email NVARCHAR(254)
AS
BEGIN
    SET NOCOUNT ON;
 
    SELECT
        u.UserID,
        u.Username,
        r.RoleName
    FROM CW2.UserProfile AS u
 
    INNER JOIN CW2.Role AS r
        ON u.RoleID = r.RoleID
 
    WHERE u.Email = @Email;
END;
GO
 
 
-- Read the change log (for administrators)
-- Give a UserID to see the history of one profile,
CREATE OR ALTER PROCEDURE CW2.GetUserLog1
    @UserID INT = NULL
AS
BEGIN
    SET NOCOUNT ON;
 
    SELECT
        LogID,
        UserID,
        Action,
        PerformedBy,
        Username,
        Email,
        FirstName,
        LastName,
        DateOfBirth,
        RoleID,
        LocationID,
        LoggedAt
    FROM CW2.UserProfileLog1
    WHERE @UserID IS NULL
       OR UserID = @UserID
    ORDER BY
        LoggedAt DESC,
        LogID DESC;
END;
GO
 
 
/*------------------------------------------------------------------- 4. update profile */

CREATE OR ALTER PROCEDURE CW2.UpdateUserProfile
    @UserID           INT,
    @PerformedBy      INT,
    @Username         NVARCHAR(50)  = NULL,
    @Email            NVARCHAR(254) = NULL,
    @FirstName        NVARCHAR(50)  = NULL,
    @LastName         NVARCHAR(50)  = NULL,
    @DateOfBirth      DATE          = NULL,
    @Bio              NVARCHAR(500) = NULL,
    @ProfilePhotoURL  NVARCHAR(500) = NULL,
    @RoleID           INT           = NULL,   
    @LocationID       INT           = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF NOT EXISTS
    (
        SELECT 1
        FROM CW2.UserProfile
        WHERE UserID = @UserID
    )
    BEGIN
        THROW 50002, 'User not found.', 1;
    END;
 
    IF @Username IS NOT NULL
    BEGIN
        SET @Username = LTRIM(RTRIM(@Username));
 
        IF @Username = ''
        BEGIN
            THROW 50003, 'Username is required.', 1;
        END;
 
        -- username cannot belong to a different user
        IF EXISTS
        (
            SELECT 1
            FROM CW2.UserProfile
            WHERE Username = @Username
              AND UserID <> @UserID
        )
        BEGIN
            THROW 50001, 'That username is already taken.', 1;
        END;
    END;
 
    BEGIN TRANSACTION;
 
        -- update the profile
        UPDATE CW2.UserProfile
        SET
            Username        = ISNULL(@Username,        Username),
            Email           = ISNULL(@Email,           Email),
            FirstName       = ISNULL(@FirstName,       FirstName),
            LastName        = ISNULL(@LastName,        LastName),
            DateOfBirth     = ISNULL(@DateOfBirth,     DateOfBirth),
            Bio             = ISNULL(@Bio,             Bio),
            ProfilePhotoURL = ISNULL(@ProfilePhotoURL, ProfilePhotoURL),
            RoleID          = ISNULL(@RoleID,          RoleID),
            LocationID      = ISNULL(@LocationID,      LocationID)
        WHERE UserID = @UserID;
 
        -- update inside the log after the profile change
        INSERT INTO CW2.UserProfileLog1
        (
            UserID,
            Action,
            PerformedBy,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        )
        SELECT
            UserID,
            'UPDATE',
            @PerformedBy,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        FROM CW2.UserProfile
        WHERE UserID = @UserID;
 
    COMMIT TRANSACTION;
END;
GO
 
 
/* ------------------------------------------------------------------- 5. Delete a profile */
 -- SavedTrail and UserPreferredActivity rows are removed automatically when the user is remove*/

CREATE OR ALTER PROCEDURE CW2.DeleteUserProfile
    @UserID      INT,
    @PerformedBy INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
 
    IF NOT EXISTS
    (
        SELECT 1
        FROM CW2.UserProfile
        WHERE UserID = @UserID
    )
    BEGIN
        THROW 50002, 'User not found.', 1;
    END;
 
    BEGIN TRANSACTION;
 
        -- update delete action inside the log and perform by who
        INSERT INTO CW2.UserProfileLog1
        (
            UserID,
            Action,
            PerformedBy,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        )
        SELECT
            UserID,
            'DELETE',
            @PerformedBy,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        FROM CW2.UserProfile
        WHERE UserID = @UserID;
 
        --  delete the profile
        DELETE FROM CW2.UserProfile
        WHERE UserID = @UserID;
 
    COMMIT TRANSACTION;
END;
GO

/*------------------------------------------------------------------- 6. prefered activity */
CREATE OR ALTER PROCEDURE CW2.GetActivityTypes
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        ActivityTypeID,
        ActivityName
    FROM CW2.ActivityType
    ORDER BY ActivityName;
END;
GO

CREATE OR ALTER PROCEDURE CW2.SetUserPreferredActivities
    @UserID          INT,
    @PerformedBy     INT,
    @ActivityTypeIDs NVARCHAR(200)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF NOT EXISTS
    (
        SELECT 1
        FROM CW2.UserProfile
        WHERE UserID = @UserID
    )
    BEGIN
        THROW 50002, 'User not found.', 1;
    END;

    -- turn the text '1,2,4' into a list of numbers
    DECLARE @Chosen TABLE (ActivityTypeID INT PRIMARY KEY);

    INSERT INTO @Chosen (ActivityTypeID)
    SELECT DISTINCT TRY_CAST(LTRIM(RTRIM(value)) AS INT)
    FROM STRING_SPLIT(@ActivityTypeIDs, ',')
    WHERE TRY_CAST(LTRIM(RTRIM(value)) AS INT) IS NOT NULL;

    -- Step 3: every chosen ID must be a real activity type
    IF EXISTS
    (
        SELECT 1
        FROM @Chosen AS c
        WHERE NOT EXISTS
        (
            SELECT 1
            FROM CW2.ActivityType AS a
            WHERE a.ActivityTypeID = c.ActivityTypeID
        )
    )
    BEGIN
        THROW 50004, 'Unknown activity type.', 1;
    END;

    BEGIN TRANSACTION;

        -- remove the old choices, then add the new ones
        DELETE FROM CW2.UserPreferredActivity
        WHERE UserID = @UserID;

        INSERT INTO CW2.UserPreferredActivity
        (
            UserID,
            ActivityTypeID
        )
        SELECT
            @UserID,
            ActivityTypeID
        FROM @Chosen;

        -- update into the log
        INSERT INTO CW2.UserProfileLog1
        (
            UserID,
            Action,
            PerformedBy,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        )
        SELECT
            UserID,
            'UPDATE',
            @PerformedBy,
            Username,
            Email,
            FirstName,
            LastName,
            DateOfBirth,
            RoleID,
            LocationID
        FROM CW2.UserProfile
        WHERE UserID = @UserID;

    COMMIT TRANSACTION;
END;
GO


 
 /*------------------------------------------------------------------- 7. check 10 procedure created and 1 view */
SELECT
    name,
    type_desc
FROM sys.objects
WHERE schema_id = SCHEMA_ID('CW2')
  AND type IN ('V', 'P')
ORDER BY
    type_desc,
    name;
GO
 

