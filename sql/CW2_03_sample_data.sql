USE [TrailAppDB4];
GO


/* ============================================================
   1. ROLES
   Administrator = ID1 
   General User  = ID2 (default)
   ============================================================ */
INSERT INTO CW2.Role
(
    RoleName
)
VALUES
    ('Administrator'),   -- RoleID 1
    ('General User');    -- RoleID 2
GO


/* ============================================================
   2. LOCATIONS
   ============================================================ */
INSERT INTO CW2.Location
(
    City,
    Region,
    Country
)
VALUES
    ('Plymouth', 'Devon',   'United Kingdom'),   -- LocationID 1
    ('London',   'England', 'United Kingdom');   -- LocationID 2
GO


/* ============================================================
   3. ACTIVITY TYPES
   ============================================================ */
INSERT INTO CW2.ActivityType
(
    ActivityName
)
VALUES
    ('Running'),    -- ActivityTypeID 1
    ('Walking'),   -- ActivityTypeID 2
    ('Hiking'),  -- ActivityTypeID 3
    ('Cycling');   -- ActivityTypeID 4
GO


/* ============================================================
   4. USERS 
   Grace Hopper     -> Admin (RoleID 1), Plymouth
   Tim Berners-Lee  -> General Usre  (RoleID 2), London
   Ada Lovelace     -> General User  (RoleID 2), no location
   ============================================================ */
EXEC CW2.CreateUserProfile
    @Username   = 'Grace Hopper',
    @Email      = 'grace@plymouth.ac.uk',
    @FirstName  = 'Grace',
    @LastName   = 'Hopper',
    @Bio        = 'Trail App administrator.',
    @RoleID     = 1,
    @LocationID = 1;
GO

EXEC CW2.CreateUserProfile
    @Username   = 'Tim Berners-Lee',
    @Email      = 'tim@plymouth.ac.uk',
    @FirstName  = 'Tim',
    @LastName   = 'Berners-Lee',
    @Bio        = 'Enjoys long city walks.',
    @RoleID     = 2,
    @LocationID = 2;
GO

EXEC CW2.CreateUserProfile
    @Username   = 'Ada Lovelace',
    @Email      = 'ada@plymouth.ac.uk',
    @FirstName  = 'Ada',
    @LastName   = 'Lovelace',
    @Bio        = 'Loves weekend trails.',
    @RoleID     = 2;
GO


/* ============================================================
   5. PREFERRED ACTIVITIES
   UserID: 1 = Grace, 2 = Tim, 3 = Ada
   ============================================================ */
INSERT INTO CW2.UserPreferredActivity
(
    UserID,
    ActivityTypeID
)
VALUES
    (1, 1),   -- Grace: Running
    (1, 2),   -- Grace: Walking
    (2, 4),   -- Tim:   Cycling
    (3, 2),   -- Ada:   Walking
    (3, 3);   -- Ada:   Hiking
GO


/* ============================================================
   6. SAVED TRAILS
   ============================================================ */
INSERT INTO CW2.SavedTrail
(
    UserID,
    TrailID
)
VALUES
    (1, 101),   -- Grace
    (1, 102),   -- Grace
    (2, 101),   -- Tim
    (3, 103);   -- Ada
GO


/* ============================================================
   7. SHOW THE VIEW 
   ============================================================ */
SELECT *
FROM CW2.vw_UserProfile
ORDER BY UserID;
GO


/* ============================================================
   8. LOG DEMO
   Grace (UserID 1, the administrator) corrects Ada's bio (UserID 3).
   Then we read Ada's history: one CREATE row (by Ada herself)
   and one UPDATE row (by Grace).
   ============================================================ */
EXEC CW2.UpdateUserProfile
    @UserID      = 3,
    @PerformedBy = 1,
    @Bio         = 'Loves weekend trails and walks.';
GO

EXEC CW2.GetUserLog1
    @UserID = 3;
GO