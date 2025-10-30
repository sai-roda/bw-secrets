from pprint import pprint
import sys
import logging
import argparse
import os
import json

from getpass import getpass

from .vault import Vault

logging.basicConfig(level=logging.DEBUG, format="[%(levelname)s] %(message)s")


def setup(args):
    logging.debug("setup")

    host = input("Host `bw serve` is running on [http://localhost]: ")
    if not host:
        host = "http://localhost"

    port = input("Port [8087]: ")
    if not port:
        port = "8087"

    base_search_folder = input(
        "Base Bitwarden vault search folder [secrets/]: ")
    if not base_search_folder:
        base_search_folder = "secrets/"
    if not base_search_folder.endswith("/"):
        base_search_folder += "/"

    password = getpass("Vault Password: ")

    config_folder = os.path.join(
        os.path.expanduser("~"), ".config", "bw-secrets")
    if not os.path.exists(config_folder):
        logging.info(f"creating folder {config_folder}")
        os.makedirs(config_folder)

    config_file = os.path.join(config_folder, "config.json")
    with open(os.path.join(config_folder, "config.json"), "w") as f:
        config_opts = {
            "host": host,
            "port": port,
            "base_search_folder": base_search_folder
        }
        json.dump(config_opts, f)
    os.chmod(config_file, 0o400)

    password_file = os.path.join(config_folder, "pass.key")
    with open(password_file, "w") as f:
        f.write(password)
    os.chmod(password_file, 0o400)


def run(args):
    logging.debug("run")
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


def main():
    parser = argparse.ArgumentParser()

    subparsers = parser.add_subparsers(help="command to run", dest="cmd")

    # config parser
    subparsers.add_parser(
        "config", help="first-time setup"
    )

    # run parser - needs folder id/name
    # and a command to run after injection
    run_parser = subparsers.add_parser(
        "run", help="run command with env variable injection"
    )

    run_parser.add_argument("--folder-id", required=False)
    run_parser.add_argument(
        "command", help="command to run after injecting the enviromental variables"
    )
    run_parser.add_argument(
        "--port", help="port Bitwarden CLI serve is on [default: 8087]")

    # parse args and run the proper command
    args = parser.parse_args()
    {
        "run": run,
        "config": setup,
    }[args.cmd](args)
