#for reusable native Streamlit helpers such as: Page headers, Section headers, Empty states

import streamlit as st


def render_page_header(
    title,
    description=None,
    eyebrow=None,
):
    """
    Render a consistent page heading.
    """

    if eyebrow:
        st.caption(eyebrow.upper())

    st.title(title)

    if description:
        st.write(description)


def render_section_header(
    title,
    description=None,
):
    """
    Render a consistent section heading.
    """

    st.subheader(title)

    if description:
        st.caption(description)


def render_empty_state(
    title,
    description,
):
    """
    Render a simple native Streamlit empty state.
    """

    with st.container(border=True):

        st.subheader(title)

        st.write(description)