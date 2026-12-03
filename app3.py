from flask import Flask, redirect
from flasgger import Swagger

from routes.profile_routes import profile_routes

app = Flask(__name__,static_folder="frontend", static_url_path="/site")

@app.route('/')
def home():
    return redirect("/site/index.html")

# Swagger: builds the documentation page at /apidocs/
# from the short descriptions written under each route.
swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "ProfileService API",
        "description": "ProfileService of the Trail App. Manages member profiles. "
                       "Log in with the email and password of your Trail App account ",
        "version": "1.0.0"
    },
    "securityDefinitions": {
        "basicAuth": {
            "type": "basic",
            "description": "Email address and password."
        }
    }
}
Swagger(app, template=swagger_template)

# Plug in all the profiles endpoints (live in routes/profile_routes.py)
app.register_blueprint(profile_routes)


# Start Flask server
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)