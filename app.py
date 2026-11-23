"""My CS50 Final Project: AniTracker"""

from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "Welcome to AniTrack!"

if __name__ == "__main__":
    app.run(debug=True)