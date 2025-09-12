# relevance_api_client.py

import requests
import time
import json

def run_agent_and_poll(
    region: str,
    project_id: str,
    api_key: str,
    agent_id: str,
    agent_params: dict
) -> dict:
    """
    Triggers a Relevance.ai agent and polls for the result using the updated API format.
    """
    # 1. Setup Authentication and Headers
    auth_token = f"{project_id}:{api_key}"
    headers = {"Authorization": auth_token, "Content-Type": "application/json"}
    
    # 2. Trigger the Agent
    trigger_endpoint = f"https://api-{region}.stack.tryrelevance.com/latest/agents/trigger"
    # The agent_params dict becomes the content of the message
    payload = {"agent_id": agent_id, "message": {"role": "user", "content": agent_params}}

    try:
        trigger_response = requests.post(trigger_endpoint, headers=headers, data=json.dumps(payload))
        trigger_response.raise_for_status()
        job = trigger_response.json()
        studio_id = job["job_info"]["studio_id"]
        job_id = job["job_info"]["job_id"]
        print(f"Job started successfully. Job ID: {job_id}")
    except requests.exceptions.RequestException as e:
        return {"error": f"Failed to trigger agent: {e}"}

    # 3. Poll for the Result
    poll_endpoint = f"https://api-{region}.stack.tryrelevance.com/latest/studios/{studio_id}/async_poll/{job_id}"
    final_result = None

    # Poll up to 30 times (e.g., 60 seconds with a 2-second sleep)
    for _ in range(30):
        try:
            status_response = requests.get(poll_endpoint, headers=headers)
            status_response.raise_for_status()
            status_data = status_response.json()

            # Check for the success message in the updates
            for update in status_data.get("updates", []):
                if update.get("type") == "chain-success":
                    print("Chain success message received.")
                    # This complex extraction is based on your working code.
                    # It handles cases where the API returns a JSON string inside other text.
                    try:
                        answer_string = update["output"]["output"]["answer"]
                        start = answer_string.find('[')
                        end = answer_string.rfind(']') + 1
                        json_string = answer_string[start:end]
                        final_result = json.loads(json_string)
                    except (KeyError, json.JSONDecodeError, TypeError) as parse_error:
                        final_result = {"error": f"Failed to parse final JSON: {parse_error}"}
                    break # Exit the inner loop once we have a result
            
            if final_result is not None:
                break # Exit the polling loop if we have a result
            
            time.sleep(2) # Wait before polling again
        except requests.exceptions.RequestException as e:
            return {"error": f"Failed during polling: {e}"}

    if final_result is None:
        return {"error": "Polling timed out. Agent took too long to respond."}
        
    return final_result