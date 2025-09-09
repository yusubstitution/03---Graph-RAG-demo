# source_data.py

# This is our "old" and incorrect document.
article_one = {
    "content": """
    To make an API request to our system, you must format the payload as an XML document.
    The root element should be <request> and contain a <user_id> and <data> tag.
    Failure to use XML will result in a 400 Bad Request error.
    This is the legacy method and should be avoided.
    """,
    "metadata": {
        "source": "CMS_Article_101",
        "date_published": "2024-03-15"
    }
}

# This is our "new" and correct document.
article_two = {
    "content": """
    The correct and updated method for making API requests is to use a JSON payload.
    The JSON object must contain the keys 'userId' and 'payloadBody'.
    All requests should be sent with the 'Content-Type: application/json' header.
    Using XML is now deprecated as of Q3 2024.
    """,
    "metadata": {
        "source": "CMS_Article_246",
        "date_published": "2024-08-01"
    }
}

# The list that will be imported by the main app
documents = [article_one, article_two]