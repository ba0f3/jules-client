import requests
import json
import os

class JulesClient:
    def __init__(self, api_key, base_url="https://jules.googleapis.com/v1alpha"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "X-Goog-Api-Key": self.api_key,
            "Content-Type": "application/json"
        }

    def list_sources(self):
        url = f"{self.base_url}/sources"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def create_session(self, prompt, source_name, starting_branch, title=None, require_plan_approval=True, automation_mode=None, organization_id=None):
        url = f"{self.base_url}/sessions"
        data = {
            "prompt": prompt,
            "sourceContext": {
                "source": source_name,
                "githubRepoContext": {
                    "startingBranch": starting_branch
                }
            },
            "requirePlanApproval": require_plan_approval
        }
        if title:
            data["title"] = title
        if automation_mode:
            data["automationMode"] = automation_mode
        if organization_id:
            data["organizationId"] = organization_id
            
        response = requests.post(url, headers=self.headers, json=data)
        response.raise_for_status()
        return response.json()

    def get_session(self, session_name):
        url = f"{self.base_url}/{session_name}"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def list_sessions(self):
        url = f"{self.base_url}/sessions"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def send_message(self, session_name, prompt):
        url = f"{self.base_url}/{session_name}:sendMessage"
        data = {"prompt": prompt}
        response = requests.post(url, headers=self.headers, json=data)
        response.raise_for_status()
        # sendMessage returns an empty response body on success
        if response.status_code == 200 and not response.content:
            return {"status": "success"}
        return response.json() if response.content else {"status": "success"}

    def approve_plan(self, session_name):
        url = f"{self.base_url}/{session_name}:approvePlan"
        response = requests.post(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def list_activities(self, session_name):
        url = f"{self.base_url}/{session_name}/activities"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

import argparse

def main():
    parser = argparse.ArgumentParser(description="Google Jules API Client")
    parser.add_argument("--api-key", help="Jules API Key (or set JULES_API_KEY env var)")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # list-sources
    subparsers.add_parser("list-sources", help="List available sources")

    # create
    create_parser = subparsers.add_parser("create", help="Create a new session (task)")
    create_parser.add_argument("prompt", help="The prompt/task description")
    create_parser.add_argument("--source", required=True, help="Source name (e.g., sources/...)")
    create_parser.add_argument("--branch", required=True, help="Starting branch")
    create_parser.add_argument("--title", help="Optional title")
    create_parser.add_argument("--org-id", help="GCP Organization ID")
    create_parser.add_argument("--no-approval", action="store_false", dest="approval", help="Skip plan approval")
    create_parser.add_argument("--auto-pr", action="store_const", const="AUTO_CREATE_PR", dest="mode", help="Enable auto PR creation")

    # list-sessions
    subparsers.add_parser("list-sessions", help="List all sessions")

    # get
    get_parser = subparsers.add_parser("get", help="Get session details")
    get_parser.add_argument("name", help="Session resource name (e.g., sessions/...)")

    # send
    send_parser = subparsers.add_parser("send", help="Send a message to a session")
    send_parser.add_argument("name", help="Session resource name")
    send_parser.add_argument("prompt", help="The message/prompt")

    # approve
    approve_parser = subparsers.add_parser("approve", help="Approve the current plan in a session")
    approve_parser.add_argument("name", help="Session resource name")

    # activities
    act_parser = subparsers.add_parser("activities", help="List activities for a session")
    act_parser.add_argument("name", help="Session resource name")

    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("JULES_API_KEY")
    if not api_key:
        print("Error: API key is required. Use --api-key or set JULES_API_KEY environment variable.")
        return

    client = JulesClient(api_key)

    try:
        if args.command == "list-sources":
            print(json.dumps(client.list_sources(), indent=2))
        elif args.command == "create":
            org_id = args.org_id or os.environ.get("JULES_ORG_ID")
            res = client.create_session(args.prompt, args.source, args.branch, args.title, args.approval, args.mode, org_id)
            print(json.dumps(res, indent=2))
        elif args.command == "list-sessions":
            print(json.dumps(client.list_sessions(), indent=2))
        elif args.command == "get":
            print(json.dumps(client.get_session(args.name), indent=2))
        elif args.command == "send":
            print(json.dumps(client.send_message(args.name, args.prompt), indent=2))
        elif args.command == "approve":
            print(json.dumps(client.approve_plan(args.name), indent=2))
        elif args.command == "activities":
            print(json.dumps(client.list_activities(args.name), indent=2))
        else:
            parser.print_help()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
