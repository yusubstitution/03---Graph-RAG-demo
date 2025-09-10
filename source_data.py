# source_data.py

# This is our "old" and incorrect document.
article_one = {
    "content": """
    [Legacy] Formatting API Requests with XML
    Status: Deprecated
    To make an API request to our system, you must format the payload as an XML document. This method is considered a legacy integration and will be fully retired at the end of Q3 2024.
    The root element of the XML payload should be <request>. This element must contain two child elements: <user_id> and <data>.
    Failure to structure the payload as a valid XML document will result in a 400 Bad Request error. While this method is still functional for existing integrations, we strongly advise migrating to the JSON format.
    """,
    "metadata": {
        "source": "CMS_Article_101",
        "date_published": "2024-03-15"
    }
}

# This is our "new" and correct document.
article_two = {
    "content": """
    Formatting API Requests with JSON
    Status: Active and Recommended
    The correct and updated method for making API requests is to use a JSON payload. This approach offers better performance and compatibility with modern development standards.
    All requests must be sent with the 'Content-Type: application/json' header. The JSON object must contain the following keys: 'userId' and 'payloadBody'.
    Using the previous XML-based method is now deprecated as of Q3 2024 and is no longer supported for new integrations. This is the recommended method for all API interactions.
    """,
    "metadata": {
        "source": "CMS_Article_246",
        "date_published": "2024-08-01"
    }
}

# The list that will be imported by the main app
documents = [article_one, article_two]