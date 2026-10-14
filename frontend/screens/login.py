import streamlit as st

from services.api import login, register


def _render_sign_in():
    with st.form("login_form"):
        email = st.text_input(
            "Email address",
            placeholder="name@hcltech.com",
        )
        password = st.text_input("Password", type="password")

        submitted = st.form_submit_button(
            "Sign in",
            use_container_width=True,
        )

    if submitted:
        if not email.strip() or not password:
            st.error("Please enter both your email and password.")
            return

        try:
            token_data = login(email, password)
            st.session_state["access_token"] = token_data["access_token"]
            st.session_state.pop("authenticated_user", None)
            st.session_state["auth_mode"] = "login"
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
        except Exception:
            st.error(
                "Unable to connect to the authentication service. "
                "Please check that the backend is running."
            )

    if st.button("Register with an invitation", use_container_width=True):
        st.session_state["auth_mode"] = "register"
        st.rerun()


def _render_registration():
    with st.form("registration_form"):
        email = st.text_input(
            "HCL email address",
            placeholder="name@hcltech.com",
        )
        invitation_code = st.text_input(
            "Invitation code",
            type="password",
        )
        password = st.text_input("Create password", type="password")
        confirm_password = st.text_input(
            "Confirm password",
            type="password",
        )

        submitted = st.form_submit_button(
            "Create account",
            use_container_width=True,
        )

    if submitted:
        normalized_email = email.strip().lower()

        if (
            normalized_email.count("@") != 1
            or normalized_email.rsplit("@", 1)[-1] != "hcltech.com"
        ):
            st.error("Use your @hcltech.com email address.")
            return

        if not invitation_code.strip():
            st.error("Enter the invitation code provided by your admin.")
            return

        if not password or len(password) < 12:
            st.error("Your password must be at least 12 characters long.")
            return

        if len(password) > 128:
            st.error("Your password must be no longer than 128 characters.")
            return

        if password != confirm_password:
            st.error("The passwords do not match.")
            return

        try:
            register(normalized_email, password, invitation_code)
            st.session_state["auth_mode"] = "login"
            st.session_state["registration_success"] = True
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
        except Exception:
            st.error(
                "Unable to connect to the authentication service. "
                "Please check that the backend is running."
            )

    if st.button("Back to sign in", use_container_width=True):
        st.session_state["auth_mode"] = "login"
        st.rerun()


def render_login():
    st.title("AI Resume Screening")
    st.subheader("Recruitment Workspace")

    if st.session_state.pop("registration_success", False):
        st.success("Account created. Sign in with your new credentials.")

    if st.session_state.get("auth_mode", "login") == "register":
        st.write("Register with your HCL email and admin-issued invitation.")
        _render_registration()
    else:
        st.write("Sign in to access the recruiter workspace.")
        _render_sign_in()