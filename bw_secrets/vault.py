import logging
import sys
import json
import requests
import os
from uuid import UUID


class Vault:
    HOST = ""
    PORT = ""
    BASE_SEARCH_FOLDER = ""
    PASSWORD_FILE = ""

    def __init__(self):
        self.__read_config()

    def __read_config(self):
        config_folder = os.path.join(
            os.path.expanduser("~"), ".config", "bw_secrets")
        config_file = os.path.join(config_folder, "config.json")
        logging.debug(config_file)
        self.PASSWORD_FILE = os.path.join(config_folder, "pass.key")
        if not os.path.exists(config_file) or not os.path.isfile(config_file):
            logging.error("Please run the setup with `bwsp config`")
            sys.exit(1)
        with open(config_file, "r") as f:
            config_opts = json.load(f)
        self.HOST = config_opts["host"]
        self.PORT = config_opts["port"]
        self.BASE_SEARCH_FOLDER = config_opts["base_search_folder"]

    def unlock_vault(self) -> bool:
        with open(self.PASSWORD_FILE, "r") as f:
            password = f.read().strip()
        unlock_url = f"{self.HOST}:{self.PORT}/unlock"
        unlock_body = json.dumps({"password": password})
        response = requests.post(
            unlock_url, unlock_body, headers={
                "Content-Type": "application/json"}
        )
        if response.status_code != 200:
            return False
        response_body = json.loads(response.text)
        return response_body["success"] == True

    def sync_vault(self) -> bool:
        response = requests.post(f"{self.HOST}:{self.PORT}/sync")
        if response.status_code != 200:
            return False
        return json.loads(response.text)["success"] == True

    def lock_vault(self) -> bool:
        lock_url = f"{self.HOST}:{self.PORT}/lock"
        response = requests.post(lock_url)
        if response.status_code != 200:
            return False
        response_body = json.loads(response.text)
        return response_body["success"] == True

    def get_vault_status(self) -> tuple[bool, str]:
        try:
            response = requests.get(f"{self.HOST}:{self.PORT}/status")
            if response.status_code != 200:
                return (False, "")
            response_body = json.loads(response.text)
            return (
                response_body["success"] == True,
                response_body["data"]["template"]["status"],
            )
        except Exception as e:
            logging.exception(e)
            sys.exit(1)
    
    def __search_folder(self, folder_name: str) -> dict | None:
        request_url = f"{self.HOST}:{self.PORT}/list/object/folders?search={self.BASE_SEARCH_FOLDER}{folder_name}"
        response = requests.get(request_url)
        if response.status_code != 200:
            logging.error("error seaching for folder")
            sys.exit(1)
        response_body = json.loads(response.text)
        if response_body["success"] != True:
            logging.error("error seaching for folder")
            sys.exit(1)
        items = response_body["data"]["data"]
        if len(items) == 0:
            logging.error(f"no folders found with name {self.BASE_SEARCH_FOLDER}{folder_name}")
        if len(items) > 1:
            logging.error(f"more than one folder found with name {self.BASE_SEARCH_FOLDER}{folder_name}")
        return items[0]["id"]

    def get_item_list_from_folder(self, folder_id) -> tuple[bool, dict]:
        if not self.__is_valid_uuid(folder_id):
            folder_id = self.__search_folder(folder_id)
        request_url = f"{self.HOST}:{self.PORT}/list/object/items?folderid={folder_id}"
        response = requests.get(request_url)
        if response.status_code != 200:
            return False, {}
        response_body = json.loads(response.text)
        if response_body["success"] != True:
            return False, {}
        items = {}
        for r in response_body["data"]["data"]:
            name = r["name"]
            secret = r["login"]["password"]
            items[name] = secret
        return True, items

    def __is_valid_uuid(self, uuid_to_test, version=4) -> bool:
        try:
            uuid_obj = UUID(uuid_to_test, version=version)
        except ValueError:
            return False
        return str(uuid_obj) == uuid_to_test
