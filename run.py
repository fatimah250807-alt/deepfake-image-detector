"""Start the web server:  python run.py   then open http://127.0.0.1:5000

debug=False: no stack traces are ever shown to users, and the model is not
loaded twice (Flask's debug reloader would start the app two times).
threaded=True: several users can be served at the same time (NFR-P3).
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
