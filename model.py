from datetime import datetime, date


# The fields a caller may send, and the longest text each one may have
ALLOWED_FIELDS = [
    "username", "email", "firstName", "lastName", "dateOfBirth",
    "bio", "profilePhotoURL", "locationId", "roleId"
]

MAX_LENGTHS = {
    "username": 50,
    "email": 254,
    "firstName": 50,
    "lastName": 50,
    "bio": 500,
    "profilePhotoURL": 500
}


# Turn the rows from the last query into a list of dictionaries
# (dates are changed to text so they can be sent as JSON)
def rows_to_list(cursor):
    columns = [column[0] for column in cursor.description]
    result = []
    for row in cursor.fetchall():
        item = dict(zip(columns, row))
        for key, value in list(item.items()):
            if isinstance(value, date):          # datetime is also a date
                item[key] = value.isoformat()
        result.append(item)
    return result


# Check the data sent by the caller.
# Returns a message if something is wrong, otherwise None.
def check_fields(data):
    for key in data:
        if key not in ALLOWED_FIELDS:
            return "Field not allowed: " + key

    for key, max_length in MAX_LENGTHS.items():
        if key in data:
            if not isinstance(data[key], str) or len(data[key]) > max_length:
                return key + " must be text of at most " + str(max_length) + " characters"

    if "dateOfBirth" in data:
        try:
            datetime.strptime(data["dateOfBirth"], "%Y-%m-%d")
        except (ValueError, TypeError):
            return "dateOfBirth must look like 2000-01-31"

    for key in ["locationId", "roleId"]:
        if key in data and not isinstance(data[key], int):
            return key + " must be a number"

    return None