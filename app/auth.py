"""
Authentication module for AppOracle Pro

Handles user login, session management, and access control.
"""

import streamlit as st
import json
import os
from pathlib import Path
from typing import Dict, Optional, Tuple
import yaml
from streamlit_authenticator import Authenticate

# Path to credentials file
CREDENTIALS_PATH = Path(__file__).parent.parent / "config" / "credentials.yaml"


def load_credentials() -> Dict:
    """Load user credentials from YAML file"""
    if not CREDENTIALS_PATH.exists():
        # Create default credentials file if not exists
        create_default_credentials()
    
    try:
        with open(CREDENTIALS_PATH, "r") as f:
            return yaml.safe_load(f)
    except Exception as e:
        st.error(f"Error loading credentials: {str(e)}")
        return {"credentials": {"usernames": {}}}


def create_default_credentials():
    """Create default credentials file with demo user"""
    config_dir = CREDENTIALS_PATH.parent
    config_dir.mkdir(parents=True, exist_ok=True)
    
    # Demo credentials (should be changed in production)
    default_creds = {
        "credentials": {
            "usernames": {
                "demo": {
                    "email": "demo@example.com",
                    "name": "Demo User",
                    "password": "$2b$12$wKm3E8wZz.0EL6G8HpjOTe6H5t9qKfF3ZvF8ZQe.ZJ3qXlOJgbKOO"  # hashed: "password123"
                }
            }
        },
        "cookie": {
            "expiry_days": 30,
            "key": "apporacle_demo_key",
            "name": "apporacle_auth"
        }
    }
    
    with open(CREDENTIALS_PATH, "w") as f:
        yaml.dump(default_creds, f)


def initialize_authenticator() -> Optional[Authenticate]:
    """Initialize Streamlit authenticator"""
    try:
        config = load_credentials()
        
        authenticator = Authenticate(
            config["credentials"],
            config["cookie"]["name"],
            config["cookie"]["key"],
            config["cookie"]["expiry_days"],
            auto_hash_passwords=False
        )
        
        return authenticator
    except Exception as e:
        st.error(f"Authentication initialization failed: {str(e)}")
        return None


def check_authentication() -> bool:
    """
    Check if user is authenticated.
    
    Returns:
        bool: True if user is authenticated, False otherwise
    """
    if "authentication_status" not in st.session_state:
        return False
    
    return st.session_state.get("authentication_status", False)


def login_widget() -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Display login widget and return authentication status.
    
    Returns:
        Tuple of (is_authenticated, username, name)
    """
    authenticator = initialize_authenticator()
    
    if authenticator is None:
        st.error("Authentication system not available")
        return False, None, None
    
    try:
        name, authentication_status, username = authenticator.login(
            location="main",
            fields={"Form name": "Login", "Username": "Username", "Password": "Password", "Login": "Login"}
        )
        
        # Store authentication status in session
        st.session_state.authentication_status = authentication_status
        st.session_state.username = username
        st.session_state.name = name
        
        return authentication_status, username, name
    except Exception as e:
        st.error(f"Login error: {str(e)}")
        return False, None, None


def logout_button():
    """Display logout button"""
    if check_authentication():
        if st.sidebar.button("🚪 Logout"):
            st.session_state.authentication_status = False
            st.session_state.username = None
            st.session_state.name = None
            st.rerun()


def get_current_user() -> Optional[str]:
    """Get current authenticated username"""
    return st.session_state.get("username", None)


def get_user_display_name() -> Optional[str]:
    """Get current user's display name"""
    return st.session_state.get("name", None)


def require_auth(func):
    """Decorator to require authentication for a function"""
    def wrapper(*args, **kwargs):
        if not check_authentication():
            st.warning("⚠️ Please login to access this page.")
            st.stop()
        return func(*args, **kwargs)
    return wrapper


def show_auth_header():
    """Display authentication status in sidebar"""
    if check_authentication():
        user_name = get_user_display_name() or get_current_user()
        st.sidebar.success(f"✅ Logged in as **{user_name}**")
        logout_button()
    else:
        st.sidebar.warning("⚠️ Not logged in")
