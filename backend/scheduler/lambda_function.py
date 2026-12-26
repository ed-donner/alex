"""
Lambda function to trigger App Runner research endpoint.
Called by EventBridge on a schedule.
"""
import os
import urllib.request
import json


def handler(event, context):
    """Trigger the research endpoint on App Runner."""
    
    app_runner_url = os.environ.get('APP_RUNNER_URL')
    if not app_runner_url:
        raise ValueError("APP_RUNNER_URL environment variable not set")
    
    # Remove any protocol if included
    if app_runner_url.startswith('https://'):
        app_runner_url = app_runner_url.replace('https://', '')
    elif app_runner_url.startswith('http://'):
        app_runner_url = app_runner_url.replace('http://', '')
    
    url = f"https://{app_runner_url}/research"
    
    # Create POST request with empty JSON body (agent will pick topic)
    data = json.dumps({}).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        method='POST',
        headers={'Content-Type': 'application/json'}
    )

    # The Researcher can run for up to 300 seconds. An error here makes this Lambda fail, and AWS records it
    with urllib.request.urlopen(req, timeout=300) as response:
        result = response.read().decode('utf-8')

    print(f"Research completed successfully: {result}")
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Research completed successfully',
            'result': result
        })
    }
