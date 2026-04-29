"""
Fixtures pour l'initialisation de la base de données
Ce script crée les données initiales nécessaires au fonctionnement de l'application
"""
import uuid
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models.profile import Profile
from app.models.permission import Permission, PermissionLevel
from app.models.user import User
from app.services.auth_service import hash_password


def create_profiles_and_permissions(db: Session):
    """Créer les profiles par défaut avec leurs permissions"""
    
    # Vérifier si des profiles existent déjà
    existing_profiles = db.query(Profile).first()
    if existing_profiles:
        print("✓ Les profiles existent déjà, skip création")
        return
    
    print("→ Création des profiles et permissions...")
    
    # Définir les profiles et leurs permissions
    profiles_config = {
        "Admin": {
            "description": "Administrateur système avec tous les droits",
            "permissions": {
                "users": "admin",
                "profiles": "admin",
                "offers": "admin",
                "candidatures": "admin",
                "evaluations": "admin",
                "interviews": "admin",
                "dashboard": "admin",
            }
        },
        "RH Manager": {
            "description": "Responsable RH avec droits complets sur le recrutement",
            "permissions": {
                "users": "read",
                "profiles": "read",
                "offers": "admin",
                "candidatures": "admin",
                "evaluations": "admin",
                "interviews": "admin",
                "dashboard": "read",
            }
        },
        "Recruteur": {
            "description": "Recruteur chargé de la gestion des candidatures",
            "permissions": {
                "users": "read",
                "profiles": "read",
                "offers": "write",
                "candidatures": "write",
                "evaluations": "write",
                "interviews": "write",
                "dashboard": "read",
            }
        },
        "Utilisateur": {
            "description": "Utilisateur standard avec accès en lecture",
            "permissions": {
                "users": "read",
                "profiles": "read",
                "offers": "read",
                "candidatures": "read",
                "evaluations": "read",
                "interviews": "read",
                "dashboard": "read",
            }
        },
    }
    
    # Créer les profiles et leurs permissions
    created_profiles = {}
    for profile_name, config in profiles_config.items():
        # Créer le profile
        profile = Profile(
            id=str(uuid.uuid4()),
            name=profile_name,
            description=config["description"]
        )
        db.add(profile)
        db.flush()  # Pour obtenir l'ID
        
        # Créer les permissions associées
        for module, level in config["permissions"].items():
            permission = Permission(
                id=str(uuid.uuid4()),
                profile_id=profile.id,
                module=module,
                level=level  # Chaîne directe: "admin", "read", "write"
            )
            db.add(permission)
        
        created_profiles[profile_name] = profile
        print(f"  ✓ Profile '{profile_name}' créé avec {len(config['permissions'])} permissions")
    
    db.commit()
    return created_profiles


def create_default_users(db: Session):
    """Créer les utilisateurs par défaut"""
    
    # Vérifier si des utilisateurs existent déjà
    existing_users = db.query(User).first()
    if existing_users:
        print("✓ Les utilisateurs existent déjà, skip création")
        return
    
    print("→ Création des utilisateurs par défaut...")
    
    # Récupérer les profiles
    admin_profile = db.query(Profile).filter(Profile.name == "Admin").first()
    rh_profile = db.query(Profile).filter(Profile.name == "RH Manager").first()
    recruteur_profile = db.query(Profile).filter(Profile.name == "Recruteur").first()
    
    if not admin_profile:
        print("  ⚠ Profile Admin non trouvé, impossible de créer les utilisateurs")
        return
    
    # Définir les utilisateurs par défaut
    default_users = [
        {
            "first_name": "Admin",
            "last_name": "Système",
            "email": "admin@hrmanagement.com",
            "login": "admin",
            "password": "Admin@123",
            "roles": "Admin",
            "profile_id": admin_profile.id if admin_profile else None,
        },
        {
            "first_name": "Marie",
            "last_name": "Dupont",
            "email": "marie.dupont@hrmanagement.com",
            "login": "mdupont",
            "password": "RH@123",
            "roles": "RH Manager",
            "profile_id": rh_profile.id if rh_profile else None,
        },
        {
            "first_name": "Jean",
            "last_name": "Martin",
            "email": "jean.martin@hrmanagement.com",
            "login": "jmartin",
            "password": "Recruteur@123",
            "roles": "Recruteur",
            "profile_id": recruteur_profile.id if recruteur_profile else None,
        },
    ]
    
    # Créer les utilisateurs
    for user_data in default_users:
        user = User(
            id=str(uuid.uuid4()),
            first_name=user_data["first_name"],
            last_name=user_data["last_name"],
            email=user_data["email"],
            login=user_data["login"],
            hashed_password=hash_password(user_data["password"]),
            roles=user_data["roles"],
            profile_id=user_data["profile_id"],
            is_deleted=False
        )
        db.add(user)
        print(f"  ✓ Utilisateur '{user_data['login']}' créé (role: {user_data['roles']})")
    
    db.commit()
    
    print("\n" + "="*60)
    print("  INFORMATIONS DE CONNEXION PAR DÉFAUT")
    print("="*60)
    for user_data in default_users:
        print(f"  Login    : {user_data['login']}")
        print(f"  Password : {user_data['password']}")
        print(f"  Role     : {user_data['roles']}")
        print("-"*60)


def init_fixtures():
    """Point d'entrée principal pour initialiser les fixtures"""
    print("\n" + "="*60)
    print("  INITIALISATION DES FIXTURES")
    print("="*60 + "\n")
    
    # Créer une session de base de données
    db = SessionLocal()
    
    try:
        # Créer les profiles et permissions
        create_profiles_and_permissions(db)
        
        # Créer les utilisateurs par défaut
        create_default_users(db)
        
        print("\n✓ Fixtures initialisées avec succès!\n")
        
    except Exception as e:
        print(f"\n✗ Erreur lors de l'initialisation des fixtures: {e}\n")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_fixtures()
