#!/usr/bin/env python3
"""
Script pour automatiser le déploiement de code sur GitHub via SSH
"""

import subprocess
import sys
import os
import requests
import json
from datetime import datetime

def run_command(command, cwd=None):
    """
    Exécute une commande shell et retourne le résultat
    """
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de l'exécution de la commande '{command}': {e}")
        print(f"Sortie d'erreur: {e.stderr}")
        return None

def get_git_status():
    """
    Vérifie l'état du dépôt Git
    """
    status = run_command("git status --porcelain")
    return status

def get_current_branch():
    """
    Obtient la branche Git actuelle
    """
    branch = run_command("git branch --show-current")
    return branch if branch else "main"

def create_github_repo(repo_name, github_token):
    """
    Crée un dépôt GitHub via l'API si celui-ci n'existe pas
    """
    headers = {
        'Authorization': f'token {github_token}',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    data = {
        'name': repo_name,
        'description': f'Depôt pour {repo_name}',
        'private': False  # Vous pouvez changer ceci à True si vous préférez des dépôts privés
    }
    
    response = requests.post('https://api.github.com/user/repos', headers=headers, json=data)
    
    if response.status_code == 201:
        print(f"Dépôt GitHub '{repo_name}' créé avec succès!")
        return True
    elif response.status_code == 422:
        # Le dépôt existe déjà
        print(f"Le dépôt GitHub '{repo_name}' existe déjà.")
        return True
    else:
        print(f"Erreur lors de la création du dépôt GitHub: {response.status_code}")
        print(response.text)
        return False

def check_github_repo_exists(repo_name, github_token):
    """
    Vérifie si un dépôt GitHub existe déjà
    """
    headers = {
        'Authorization': f'token {github_token}',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    response = requests.get(f'https://api.github.com/repos/{github_token}/{repo_name}', headers=headers)
    
    return response.status_code == 200

def load_github_credentials():
    """
    Charge les identifiants GitHub depuis le fichier credentials/github.json
    """
    try:
        # Construction du chemin relatif vers le fichier d'identifiants
        credentials_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'credentials', 'github.json')
        
        with open(credentials_path, 'r', encoding='utf-8') as f:
            creds = json.load(f)
            return creds.get('username'), creds.get('token')
    except FileNotFoundError:
        print(f"Fichier d'identifiants non trouvé: {credentials_path}")
        return None, None
    except json.JSONDecodeError:
        print(f"Erreur de lecture du fichier d'identifiants: {credentials_path}")
        return None, None
    except Exception as e:
        print(f"Erreur lors du chargement des identifiants GitHub: {e}")
        return None, None

def deploy_to_github(repo_name, ssh_username="your-username", github_token=None):
    # Charger les identifiants GitHub depuis le fichier de configuration
    username, token = load_github_credentials()
    
    if token:
        # Si un token est disponible dans le fichier, l'utiliser
        github_token = token
        # Et utiliser le nom d'utilisateur du fichier s'il est fourni
        ssh_username = username if username else ssh_username
    
    print(f"Début du déploiement vers GitHub: {repo_name}")
    
    # Vérifier si on est dans un dépôt Git
    if not os.path.exists(".git"):
        print("Erreur: Ce n'est pas un dépôt Git.")
        return False
    
    # Si un token GitHub est fourni, vérifier si le dépôt existe ou le créer
    if github_token:
        print("Vérification de l'existence du dépôt GitHub...")
        if not check_github_repo_exists(repo_name, github_token):
            print(f"Le dépôt '{repo_name}' n'existe pas. Création en cours...")
            if not create_github_repo(repo_name, github_token):
                print("Impossible de créer le dépôt GitHub.")
                return False
        else:
            print(f"Le dépôt '{repo_name}' existe déjà.")
    """
    Fonction principale pour déployer le code sur GitHub via SSH
    """
    print(f"Début du déploiement vers GitHub: {repo_name}")
    
    # Vérifier si on est dans un dépôt Git
    if not os.path.exists(".git"):
        print("Erreur: Ce n'est pas un dépôt Git.")
        return False
    
    # Si un token GitHub est fourni, vérifier si le dépôt existe ou le créer
    if github_token:
        print("Vérification de l'existence du dépôt GitHub...")
        if not check_github_repo_exists(repo_name, github_token):
            print(f"Le dépôt '{repo_name}' n'existe pas. Création en cours...")
            if not create_github_repo(repo_name, github_token):
                print("Impossible de créer le dépôt GitHub.")
                return False
        else:
            print(f"Le dépôt '{repo_name}' existe déjà.")
    
    # Obtenir l'état actuel
    status = get_git_status()
    if not status:
        print("Aucun changement à committer.")
        return True
    
    print("Changements détectés:")
    print(status)
    
    # Ajouter tous les fichiers modifiés
    result = run_command("git add .")
    if result is None:
        print("Erreur lors de l'ajout des fichiers.")
        return False
    
    # Créer un commit avec un message automatique
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    commit_message = f"Automated deployment {timestamp}"
    
    result = run_command(f'git commit -m "{commit_message}"')
    if result is None:
        print("Aucun changement à committer ou erreur lors du commit.")
        # Si aucun changement, on continue quand même
        pass
    
    # Définir l'URL distante au format SSH
    remote_url = f"git@github.com:{ssh_username}/{repo_name}.git"
    
    # Vérifier si l'origine existe déjà
    current_origin = run_command("git remote get-url origin")
    
    if current_origin:
        if "github.com" in current_origin:
            # Si l'origine existe et que c'est un dépôt GitHub, on la met à jour
            print(f"Mise à jour de l'origine vers: {remote_url}")
            result = run_command(f"git remote set-url origin {remote_url}")
            if result is None:
                print("Erreur lors de la mise à jour de l'URL distante.")
                return False
        else:
            # Si l'origine existe mais n'est pas GitHub, on la remplace
            print(f"Définition de l'origine vers: {remote_url}")
            result = run_command(f"git remote set-url origin {remote_url}")
            if result is None:
                print("Erreur lors de la définition de l'URL distante.")
                return False
    else:
        # Si aucune origine n'existe, on l'ajoute
        print(f"Ajout de l'origine: {remote_url}")
        result = run_command(f"git remote add origin {remote_url}")
        if result is None:
            print("Erreur lors de l'ajout de l'URL distante.")
            return False
    
    # Obtenir la branche actuelle
    current_branch = get_current_branch()
    print(f"Envoi vers la branche: {current_branch}")
    
    # Effectuer le push
    result = run_command(f"git push origin {current_branch}")
    if result is None:
        print("Erreur lors du push vers GitHub.")
        return False
    
    print(f"Déploiement réussi vers: {remote_url}")
    return True

def main():
    if len(sys.argv) != 2:
        print("Usage: python github_deploy.py <repo_name>")
        print("Exemple: python github_deploy.py openclaw-skills")
        print("Le nom d'utilisateur et le token sont automatiquement chargés depuis credentials/github.json")
        return 1
    
    repo_name = sys.argv[1]
    
    success = deploy_to_github(repo_name)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())