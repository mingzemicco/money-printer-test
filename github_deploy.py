#!/usr/bin/env python3
"""
Script pour automatiser le déploiement de code sur GitHub via SSH
"""

import subprocess
import sys
import os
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

def deploy_to_github(repo_name, ssh_username="your-username"):
    """
    Fonction principale pour déployer le code sur GitHub via SSH
    """
    print(f"Début du déploiement vers GitHub: {repo_name}")
    
    # Vérifier si on est dans un dépôt Git
    if not os.path.exists(".git"):
        print("Erreur: Ce n'est pas un dépôt Git.")
        return False
    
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
    if len(sys.argv) != 3:
        print("Usage: python github_deploy.py <repo_name> <github_username>")
        print("Exemple: python github_deploy.py openclaw-skills votre_nom_utilisateur")
        return 1
    
    repo_name = sys.argv[1]
    github_username = sys.argv[2]
    
    success = deploy_to_github(repo_name, github_username)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())