"""
run.py — Entry point for GymRetain AI Flask application.
"""
import os
from dotenv import load_dotenv
from app import create_app
from app.utils.db_check import test_database_connection, get_db_info, print_db_startup_banner

load_dotenv()

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_DEBUG', '1') == '1'

    # Check database status and print diagnostic banner to terminal output
    is_connected, error_msg = test_database_connection(app, force=True)
    db_info = get_db_info(app)
    print_db_startup_banner(is_connected, db_info, error_msg, port=port)

    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug_mode
    )

