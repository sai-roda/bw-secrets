from pprint import pprint
import sys
import logging
import argparse
import os

from .vault import Vault

logging.basicConfig(level=logging.DEBUG, format="[%(levelname)s] %(message)s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder-id", required=False)
    parser.add_argument(
        "command", help="command to run after injecting the enviromental variables"
    )
    parser.add_argument("--port", help="port Bitwarden CLI serve is on [default: 8087]")

    args = parser.parse_args()

    folder_id = args.folder_id
    command = args.command

    vault = Vault(port=args.port)
    # check status
    check, status = vault.get_vault_status()
    if check == False:
        logging.error("something went wrong checking vault status")
        sys.exit(1)

    if status == "locked":
        if vault.unlock_vault() != True:
            logging.error("something went wrong with unlocking the vault")
            sys.exit(1)
        logging.info("vault unlocked")

    if vault.sync_vault() == False:
        logging.error("something went wrong with syncing the vault")
        vault.lock_vault()
        sys.exit(1)

    items = vault.get_item_list_from_folder(folder_id)
    pprint(items)
    environ_items: dict = items[1]

    if vault.lock_vault() != True:
        logging.error("something went wrong while locking the vault")
        sys.exit(1)
    logging.info("vault locked")

    logging.info("injecting environmental variables")
    for key, val in environ_items.items():
        os.environ[key] = val
    logging.debug(f"command = {command}")
    return_code = os.system(command) % 255
    logging.debug(f"command exited with code {return_code}")
