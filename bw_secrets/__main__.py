import requests
import json
from pprint import pprint
import sys
import logging
import argparse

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


def lock_vault() -> bool:
    lock_url = f"{URL}/lock"
    response = requests.post(lock_url)
    if response.status_code != 200:
        return False
    response_body = json.loads(response.text)
    return response_body["success"] == True


def get_vault_status() -> tuple[bool, str]:
    response = requests.get(f"{URL}/status")
    if response.status_code != 200:
        return (False, "")
    response_body = json.loads(response.text)
    return (
        response_body["success"] == True,
        response_body["data"]["template"]["status"],
    )

def main():  
    # check status
    check, status = get_vault_status()
    if check == False:
        print("something went wrong checking vault status")

    if status == "locked":
        if unlock_vault(PASSWORD_FILE) != True:
            print("something went wrong")
            sys.exit(1)
        print("vault unlocked")
    else:
        if lock_vault() != True:
            print("something went wrong while locking the vault")
            sys.exit(1)
        print("vault locked")
