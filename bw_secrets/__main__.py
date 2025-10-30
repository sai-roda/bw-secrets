import requests
import json
from pprint import pprint
import sys
import logging
import argparse
import os

logging.basicConfig(level=logging.DEBUG, format="[%(levelname)s] %(message)s")

PORT = "8087"
URL = f"http://localhost:{PORT}"
PASSWORD_FILE = "./dev_bw-password-file"


def unlock_vault(password_file_path: str) -> bool:
    with open(password_file_path, "r") as f:
        password = f.read().strip()
    unlock_url = f"{URL}/unlock"
    unlock_body = json.dumps({"password": password})
    response = requests.post(
        unlock_url, unlock_body, headers={"Content-Type": "application/json"}
    )
    if response.status_code != 200:
        return False
    response_body = json.loads(response.text)
    return response_body["success"] == True

def sync_vault() -> bool:
    response = requests.post(f"{URL}/sync")
    if response.status_code != 200:
        return False
    return json.loads(response.text)["success"] == True


def lock_vault() -> bool:
    lock_url = f"{URL}/lock"
    response = requests.post(lock_url)
    if response.status_code != 200:
        return False
    response_body = json.loads(response.text)
    return response_body["success"] == True


def get_vault_status() -> tuple[bool, str]:
    try:
        response = requests.get(f"{URL}/status")
        if response.status_code != 200:
            return (False, "")
        response_body = json.loads(response.text)
        return (
            response_body["success"] == True,
            response_body["data"]["template"]["status"],
        )
    except Exception as e:
        logging.error("bad")
        sys.exit(e)

def get_item_list_from_folder(folder_id) -> tuple[bool, dict]:
    request_url = f"{URL}/list/object/items?folderid={folder_id}"
    response = requests.get(request_url)
    if response.status_code != 200:
        return False, []
    response_body = json.loads(response.text)
    if response_body["success"] != True:
        return False, []
    # return True, response_body["data"]["data"]
    items = {}
    for r in response_body["data"]["data"]:
        name = r["name"]
        secret = r["login"]["password"]
        items[name] = secret
    return True, items

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder-id", required=False)
    parser.add_argument("command", help="command to run after injecting the enviromental variables")
    parser.add_argument("--port", help="port Bitwarden CLI serve is on [default: 8087]")
    
    args = parser.parse_args()
    
    folder_id = args.folder_id
    command = args.command
    port = args.port
    
    if port is not None:
        global PORT
        global URL
        PORT = port
        URL = f"http://localhost:{PORT}"
    # check status
    check, status = get_vault_status()
    if check == False:
        logging.error("something went wrong checking vault status")
        sys.exit(1)

    if status == "locked":
        if unlock_vault(PASSWORD_FILE) != True:
            logging.error("something went wrong with unlocking the vault")
            sys.exit(1)
        logging.info("vault unlocked")
    
    if sync_vault() == False:
        logging.error("something went wrong with syncing the vault")
        lock_vault()
        sys.exit(1)

    items = get_item_list_from_folder(folder_id)
    pprint(items)
    environ_items: dict = items[1]

    if lock_vault() != True:
        logging.error("something went wrong while locking the vault")
        sys.exit(1)
    logging.info("vault locked")
    
    logging.info("injecting environmental variables")
    for key, val in environ_items.items():
        os.environ[key] = val
    logging.debug(f"command = {command}")
    return_code = os.system(command) % 255
    logging.debug(f"command exited with code {return_code}")
