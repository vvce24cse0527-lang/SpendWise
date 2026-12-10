from pathlib import Path
import shlex

import pulumi
from pulumi_command import local

# Locate the SpendWise project root.
project_root = Path(__file__).resolve().parents[2]
deployment_dir = project_root / "deployment"

nginx_dir = deployment_dir / "nginx"
prometheus_dir = deployment_dir / "prometheus"

# Create deployment directories.
create_command = (
    f"mkdir -p {shlex.quote(str(nginx_dir))} "
    f"{shlex.quote(str(prometheus_dir))}"
)

# Remove only empty directories when the resource is destroyed.
delete_command = (
    f"rmdir {shlex.quote(str(prometheus_dir))} "
    f"{shlex.quote(str(nginx_dir))} "
    f"{shlex.quote(str(deployment_dir))} 2>/dev/null || true"
)

deployment_directories = local.Command(
    "spendwise-deployment-directories",
    create=create_command,
    delete=delete_command,
    triggers=[
        str(nginx_dir),
        str(prometheus_dir),
    ],
)

# Export deployment paths.
pulumi.export("deployment_directory", str(deployment_dir))
pulumi.export("nginx_directory", str(nginx_dir))
pulumi.export("prometheus_directory", str(prometheus_dir))
