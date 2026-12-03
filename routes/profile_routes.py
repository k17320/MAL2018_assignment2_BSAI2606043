import os
import pyodbc
import requests
from flask import Blueprint, jsonify, request

from database import get_connection
from model import rows_to_list, check_fields

# A Blueprint is a group of routes kept in their own file.
# app.py plugs this group into the Flask app.
profile_routes = Blueprint("profile_routes", __name__)

AUTH_URL = os.environ.get(
    "AUTH_URL",
    "https://web.socem.plymouth.ac.uk/COMP2001/auth/api/users"
)


# ------------------------------------------------------------
# Helper functions
# ------------------------------------------------------------

# Ask the Authenticator API if the email and password are correct.
# Returns the email if verified, otherwise None.
def verify_login():
    auth = request.authorization          # the Basic Auth details sent by the caller
    if auth is None:
        return None

    try:
        response = requests.post(
            AUTH_URL,
            json={"email": auth.username, "password": auth.password},
            timeout=10
        )
        result = response.json()
    except Exception:
        return None                        # any problem = login fails

    if result == ["Verified", "True"]:
        return auth.username
    return None


# Find the Trail App profile (UserID, Username, RoleName) for an email.
# Returns None if this person has no profile yet.
def get_current_user(email):
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("EXEC CW2.GetUserByEmail @Email = ?", email)
        return cursor.fetchone()
    finally:
        if conn:
            conn.close()


# Check the login AND find the profile.
# Returns (user, None) if all is well, or (None, error_response) if not.
def check_login():
    email = verify_login()
    if email is None:
        return None, (jsonify({"error": "Login failed."}), 401)

    try:
        current_user = get_current_user(email)
    except Exception as e:
        print("DATABASE ERROR:", e)
        return None, (jsonify({"error": "Server error."}), 500)

    if current_user is None:
        return None, (jsonify({"error": "No profile for this account."}), 403)

    return current_user, None


def is_admin(user):
    return user.RoleName == "Administrator"


# Turn a database error into a safe message (never send the raw error back)
def database_error(e):
    print("DATABASE ERROR:", e)            # the real error is shown in the terminal only
    message = str(e)
    if "50001" in message:
        return jsonify({"error": "That username already been use."}), 409
    if "50002" in message:
        return jsonify({"error": "User not found."}), 404
    if "50003" in message:
        return jsonify({"error": "Username is required."}), 400
    if "50004" in message:
        return jsonify({"error": "Unknown activity type."}), 400
    if "(2601)" in message or "(2627)" in message:
        return jsonify({"error": "That value is already used."}), 409
    if "(547)" in message:
        return jsonify({"error": "A value is not valid (email format, role or location)."}), 400
    return jsonify({"error": "Database error."}), 500


# ------------------------------------------------------------
# CREATE a profile  (POST /profiles)
# ------------------------------------------------------------
@profile_routes.route('/profiles', methods=['POST'])
def create_profile():
    """
    Create my profile
    logged in person who has no profile may creates one profile with only a username. The email comes from the login and the role is always General User (default).
    ---
    tags:
      - Profiles
    security:
      - basicAuth: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - username
          properties:
            username:
              type: string
              example: Tim Berners-Lee
    responses:
      201:
        description: Profile created
        schema:
          type: object
          properties:
            message:
              type: string
              example: Profile created.
            userId:
              type: integer
              example: 4
      400:
        description: The body is not JSON with only a username, or the username is not valid
      401:
        description: Login failed
      409:
        description: You already have a profile, or the username is already taken
    """
    # The person must be logged in, and does not have a profile yet
    email = verify_login()
    if email is None:
        return jsonify({"error": "Login failed."}), 401

    try:
        if get_current_user(email) is not None:
            return jsonify({"error": "You already have a profile."}), 409
    except Exception as e:
        print("DATABASE ERROR:", e)
        return jsonify({"error": "Server error."}), 500

    # Only a username is accepted
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data.keys()) != {"username"}:
        return jsonify({"error": "Send JSON with only a username."}), 400

    problem = check_fields(data)
    if problem:
        return jsonify({"error": problem}), 400

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # The email comes from the login, so the profile is linked to this account.
        #
        cursor.execute(
            "EXEC CW2.CreateUserProfile @Username = ?, @Email = ?",
            data["username"], email
        )
        row = cursor.fetchone()
        conn.commit()                      # save the changes

        response = jsonify({"message": "Profile created.", "userId": row.NewUserID})
        response.status_code = 201
        response.headers["Location"] = "/profiles/" + str(row.NewUserID)
        return response

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------
# READ all profiles  (GET /profiles)  - administrator only
# ------------------------------------------------------------
@profile_routes.route('/profiles', methods=['GET'])
def get_all_profiles():
    """
    List all profiles
    Administrators only. view all profile.
    ---
    tags:
      - Administrator
    security:
      - basicAuth: []
    responses:
      200:
        description: A list of all profiles
        schema:
          type: array
          items:
            type: object
            properties:
              UserID:
                type: integer
              Username:
                type: string
              FirstName:
                type: string
              LastName:
                type: string
              Email:
                type: string
              DateOfBirth:
                type: string
              Bio:
                type: string
              ProfilePhotoURL:
                type: string
              CreatedDate:
                type: string
              RoleName:
                type: string
              City:
                type: string
              Region:
                type: string
              Country:
                type: string
      401:
        description: Login failed
      403:
        description: You are not an administrator, or you have no profile
    """
    current_user, error = check_login()
    if error:
        return error

    if not is_admin(current_user):
        return jsonify({"error": "Administrators only."}), 403

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("EXEC CW2.GetAllUserProfiles")
        return jsonify(rows_to_list(cursor)), 200

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------
# READ one profile  (GET /profiles/<id>)
# ------------------------------------------------------------
@profile_routes.route('/profiles/<int:user_id>', methods=['GET'])
def get_profile(user_id):
    """
    View a profile
    You can view your own profile. An administrator can view any profile.
    ---
    tags:
      - Profiles
    security:
      - basicAuth: []
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: The UserID of the profile
    responses:
      200:
        description: The profile
        schema:
          type: object
          properties:
            UserID:
              type: integer
            Username:
              type: string
            FirstName:
              type: string
            LastName:
              type: string
            Email:
              type: string
            DateOfBirth:
              type: string
            Bio:
              type: string
            ProfilePhotoURL:
              type: string
            CreatedDate:
              type: string
            RoleName:
              type: string
            City:
              type: string
            Region:
              type: string
            Country:
              type: string
            savedTrails:
              type: array
              items:
                type: object
                properties:
                  TrailID:
                    type: integer
                  SavedDate:
                    type: string
            preferredActivities:
              type: array
              items:
                type: object
                properties:
                  ActivityTypeID:
                    type: integer
                  ActivityName:
                    type: string
      401:
        description: Login failed
      403:
        description: You are not allowed to view this profile, or you have no profile
      404:
        description: User not found
    """
    current_user, error = check_login()
    if error:
        return error

    # general user can view own profile, administrator can see all user profile by using their id
    if not is_admin(current_user) and current_user.UserID != user_id:
        return jsonify({"error": "You are not allowed to view this profile."}), 403

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # ? is a placeholder, so the value can never be treated as SQL
        cursor.execute("EXEC CW2.GetUserProfile @UserID = ?", user_id)
        profile = rows_to_list(cursor)[0]

        cursor.execute("EXEC CW2.GetUserSavedTrails @UserID = ?", user_id)
        profile["savedTrails"] = rows_to_list(cursor)

        cursor.execute("EXEC CW2.GetUserPreferredActivities @UserID = ?", user_id)
        profile["preferredActivities"] = rows_to_list(cursor)

        return jsonify(profile), 200

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------
# UPDATE a profile  (PUT /profiles/<id>)
#
# ------------------------------------------------------------
@profile_routes.route('/profiles/<int:user_id>', methods=['PUT'])
def update_profile(user_id):
    """
    Update a profile
    You can update your own profile. An administrator can update any profile. Only an administrator can change email or roleId.
    ---
    tags:
      - Profiles
    security:
      - basicAuth: []
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: The UserID of the profile
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            username:
              type: string
              example: Ada Lovelace
            firstName:
              type: string
              example: Ada
            lastName:
              type: string
              example: Lovelace
            dateOfBirth:
              type: string
              example: "2000-01-31"
            bio:
              type: string
              example: Loves weekend trails.
            profilePhotoURL:
              type: string
              example: "https://example.com/photo.jpg"
            locationId:
              type: integer
              example: 1
            email:
              type: string
              description: Administrator only
              example: ada@plymouth.ac.uk
            roleId:
              type: integer
              description: Administrator only
              example: 2
    responses:
      200:
        description: Profile updated
        schema:
          type: object
          properties:
            message:
              type: string
              example: Profile updated.
      400:
        description: The body is empty or a field is not valid
      401:
        description: Login failed
      403:
        description: Not your profile, or only an administrator can change email or role
      404:
        description: User not found
      409:
        description: The username or email is already used
    """
    current_user, error = check_login()
    if error:
        return error

    admin = is_admin(current_user)

    # Only your own profile, unless you are an administrator
    if not admin and current_user.UserID != user_id:
        return jsonify({"error": "You are not allowed to change this profile."}), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or len(data) == 0:
        return jsonify({"error": "Send the fields to change as JSON."}), 400

    # Only an administrator may change an email or a role
    if not admin and ("roleId" in data or "email" in data):
        return jsonify({"error": "Only an administrator can change email or role."}), 403

    problem = check_fields(data)
    if problem:
        return jsonify({"error": problem}), 400

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # data.get(...) gives None when a field was not sent, and None means "keep the old value"
        cursor.execute(
            "EXEC CW2.UpdateUserProfile "
            "@UserID = ?, @PerformedBy = ?, @Username = ?, @Email = ?, "
            "@FirstName = ?, @LastName = ?, @DateOfBirth = ?, @Bio = ?, "
            "@ProfilePhotoURL = ?, @RoleID = ?, @LocationID = ?",
            user_id,
            current_user.UserID,
            data.get("username"),
            data.get("email"),
            data.get("firstName"),
            data.get("lastName"),
            data.get("dateOfBirth"),
            data.get("bio"),
            data.get("profilePhotoURL"),
            data.get("roleId"),
            data.get("locationId")
        )
        conn.commit()                      # save the changes

        return jsonify({"message": "Profile updated."}), 200

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------
# DELETE a profile  (DELETE /profiles/<id>)
# Your own profile, or any profile if you are an administrator.
# ------------------------------------------------------------
@profile_routes.route('/profiles/<int:user_id>', methods=['DELETE'])
def delete_profile(user_id):
    """
    Delete a profile
    Deletes the profile and all its saved trails and preferred activities. You can delete your own profile. An administrator can delete any profile.
    ---
    tags:
      - Profiles
    security:
      - basicAuth: []
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: The UserID of the profile
    responses:
      200:
        description: Profile deleted
        schema:
          type: object
          properties:
            message:
              type: string
              example: Profile deleted.
      401:
        description: Login failed
      403:
        description: You are not allowed to delete this profile, or you have no profile
      404:
        description: User not found
    """
    current_user, error = check_login()
    if error:
        return error

    if not is_admin(current_user) and current_user.UserID != user_id:
        return jsonify({"error": "You are not allowed to delete this profile."}), 403

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "EXEC CW2.DeleteUserProfile @UserID = ?, @PerformedBy = ?",
            user_id, current_user.UserID
        )
        conn.commit()                      # save the changes

        return jsonify({"message": "Profile deleted."}), 200

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------
# READ the change log of a profile  (GET /profiles/<id>/log)
# Administrator only
# ------------------------------------------------------------
@profile_routes.route('/profiles/<int:user_id>/log', methods=['GET'])
def get_profile_log(user_id):
    """
    View the change log of a profile
    Administrators only. Lists every create, update and delete of the profile, newest first, with who made the change.
    ---
    tags:
      - Administrator
    security:
      - basicAuth: []
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: The UserID of the profile
    responses:
      200:
        description: The log entries (an empty list if there are none)
        schema:
          type: array
          items:
            type: object
            properties:
              LogID:
                type: integer
              UserID:
                type: integer
              Action:
                type: string
                example: UPDATE
              PerformedBy:
                type: integer
              Username:
                type: string
              Email:
                type: string
              FirstName:
                type: string
              LastName:
                type: string
              DateOfBirth:
                type: string
              RoleID:
                type: integer
              LocationID:
                type: integer
              LoggedAt:
                type: string
      401:
        description: Login failed
      403:
        description: You are not an administrator, or you have no profile
    """
    current_user, error = check_login()
    if error:
        return error

    if not is_admin(current_user):
        return jsonify({"error": "Administrators only."}), 403

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("EXEC CW2.GetUserLog1 @UserID = ?", user_id)
        return jsonify(rows_to_list(cursor)), 200

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------
# (GET /me)  - used by the website's login page
# ------------------------------------------------------------
@profile_routes.route('/me', methods=['GET'])
def get_me():
    """
    Check my login
    Checks the email and password and returns who you are. hasProfile is false when the account has no profile yet (use POST /profiles to create one).
    ---
    tags:
      - Profiles
    security:
      - basicAuth: []
    responses:
      200:
        description: Login accepted
        schema:
          type: object
          properties:
            hasProfile:
              type: boolean
            userId:
              type: integer
            username:
              type: string
            roleName:
              type: string
      401:
        description: Login failed
    """
    email = verify_login()
    if email is None:
        return jsonify({"error": "Login failed."}), 401

    try:
        user = get_current_user(email)
    except Exception as e:
        print("DATABASE ERROR:", e)
        return jsonify({"error": "Server error."}), 500

    if user is None:
        return jsonify({"hasProfile": False}), 200

    return jsonify({
        "hasProfile": True,
        "userId": user.UserID,
        "username": user.Username,
        "roleName": user.RoleName
    }), 200

# ------------------------------------------------------------
# LIST the activity types  (GET /activities)
# ------------------------------------------------------------
@profile_routes.route('/activities', methods=['GET'])
def get_activities():
    """
    List activity types
    Returns every activity type a profile can choose as a preference.
    ---
    tags:
      - Profiles
    security:
      - basicAuth: []
    responses:
      200:
        description: The activity types
        schema:
          type: array
          items:
            type: object
            properties:
              ActivityTypeID:
                type: integer
              ActivityName:
                type: string
      401:
        description: Login failed
      403:
        description: You have no profile
    """
    current_user, error = check_login()
    if error:
        return error

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("EXEC CW2.GetActivityTypes")
        return jsonify(rows_to_list(cursor)), 200

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()

# ------------------------------------------------------------
# SET the preferred activities  (PUT /profiles/<id>/activities)
# 
# ------------------------------------------------------------
@profile_routes.route('/profiles/<int:user_id>/activities', methods=['PUT'])
def set_preferred_activities(user_id):
    """
    Update preferred activities
    Replaces the preferred activities of a profile with the list sent. An empty list removes all of them. You can change your own. An administrator can change any profile.
    ---
    tags:
      - Profiles
    security:
      - basicAuth: []
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: The UserID of the profile
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - activityTypeIds
          properties:
            activityTypeIds:
              type: array
              items:
                type: integer
              example: [1, 2]
    responses:
      200:
        description: Preferred activities updated
        schema:
          type: object
          properties:
            message:
              type: string
              example: Preferred activities updated.
      400:
        description: The body is not a list of numbers, or an activity type does not exist
      401:
        description: Login failed
      403:
        description: Not your profile
      404:
        description: User not found
    """
    current_user, error = check_login()
    if error:
        return error

    if not is_admin(current_user) and current_user.UserID != user_id:
        return jsonify({"error": "You are not allowed to change this profile."}), 403

    data = request.get_json(silent=True)
    ids = data.get("activityTypeIds") if isinstance(data, dict) else None
    if (not isinstance(ids, list) or len(ids) > 20
            or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids)):
        return jsonify({"error": "Send activityTypeIds as a list of up to 20 numbers."}), 400

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "EXEC CW2.SetUserPreferredActivities @UserID = ?, @PerformedBy = ?, @ActivityTypeIDs = ?",
            user_id, current_user.UserID, ",".join(str(i) for i in ids)
        )
        conn.commit()                      # save the changes

        return jsonify({"message": "Preferred activities updated."}), 200

    except pyodbc.Error as e:
        return database_error(e)

    finally:
        if conn:
            conn.close()