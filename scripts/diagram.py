# diagram.py
from diagrams import Diagram, Cluster, Edge
from diagrams.onprem.vcs import Github
from diagrams.onprem.ci import GithubActions
from diagrams.onprem.client import Client
from diagrams.aws.integration import Eventbridge, SimpleNotificationServiceSnsEmailNotification
from diagrams.aws.compute import ECR, EC2ContainerRegistry, Lambda
from diagrams.aws.storage import S3
from diagrams.aws.security import SecretsManager, IdentityAndAccessManagementIamRole
from diagrams.aws.management import Cloudwatch, CloudwatchLogs, CloudwatchAlarm
from diagrams.aws.database import RDSPostgresqlInstance
from diagrams.aws.network import APIGateway, CloudFront
from diagrams.programming.flowchart import PredefinedProcess, Decision

graph_attr = {
    "concentrate": "true",
    "splines": "spline",
}

with Diagram(
    "Architecture Overview",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    filename='assets/images/architecture_overview'
):

    repo = Github("Repo")
    role = IdentityAndAccessManagementIamRole("OIDC Role")
    ecr = ECR("ECR (data-pipeline image)")

    with Cluster("Github Actions"):
        test = Decision("Unit Test")
        build = GithubActions("Build & Push")
        test >> Edge(label="on pass") >> build
        role >> Edge(label="OIDC auth", style="dashed") >> build

    repo >> Edge(label="push") >> test
    build >> Edge(label="ECR\n(data-pipeline image)") >> ecr

    secrets_manager = SecretsManager("AWS Secrets Manager")
    pipeline_role = IdentityAndAccessManagementIamRole("Task Execution Role")
    preflight = Decision("Preflight check:\nkey not expired,\nendpoints up,\nfresh data available")

    with Cluster("Schedulers"):
        quarterly_scheduler = Eventbridge("EventBridge\nScheduler (Quarterly check)")
        weekly_scheduler = Eventbridge("EventBridge\nScheduler (Weekly check)")

    with Cluster("Fargate"):
        with Cluster("Quarterly"):
            quarterly_container = EC2ContainerRegistry("Container (Quarterly Data Collection)")
            quarterly_sources = PredefinedProcess(
                "Pull if new:\nTIGER/Line (boundaries)\neGRID (plant CO2, annual)\nUSGS Water Use (5yr, county)"
            )
            quarterly_container >> Edge(label="check version, fetch") >> quarterly_sources

        with Cluster("Weekly"):
            weekly_container = EC2ContainerRegistry("Container (Weekly Data Collection)")
            weekly_sources = PredefinedProcess(
                "Pull:\nEIA-930 (energy + CO2)\nUSGS WDFN (water gauges)"
            )
            weekly_container >> Edge(label="check version, fetch") >> weekly_sources

    with Cluster("Logs & Metrics", direction='TB'):
        logs_metrics = Cloudwatch("CloudWatch Logs")

        cloudwatchlogs = CloudwatchLogs("Logs")
        cloudwatchalarms = CloudwatchAlarm("Alarms")
        email_notification = SimpleNotificationServiceSnsEmailNotification("Simple Notification System (Email)")

    with Cluster("Storage"):
        raw = S3("S3 raw")
        stage = S3("S3 stage\n(cleaned)")
        dim_fact = RDSPostgresqlInstance("RDS PostgreSQL + PostGIS\n(dim_fact / polygon data)\ndb.t4g.micro, single-AZ")
        raw >> Edge(label="dbt") >> stage >> Edge(label="dbt") >> dim_fact

    with Cluster("Serving Layer"):
        api_gw = APIGateway("API Gateway")
        api_lambda = Lambda("Lambda\n(container image)\nspatial queries")
        geojson_export = PredefinedProcess("Post-dbt export:\nGeoJSON snapshot")
        geojson_s3 = S3("S3\n(GeoJSON exports)")
        cloudfront = CloudFront("CloudFront")

        api_gw >> api_lambda
        dim_fact >> Edge(label="live query", style="dashed") >> api_lambda
        dim_fact >> Edge(label="on refresh") >> geojson_export >> geojson_s3 >> cloudfront

    d3_client = Client("D3 Frontend\n(Browser)")
    d3_client >> Edge(label="interactive query") >> api_gw
    d3_client >> Edge(label="static/initial load") >> cloudfront

    ecr >> Edge(label="pulls image", style="dashed") >> [quarterly_scheduler, weekly_scheduler]
    quarterly_scheduler >> Edge(label="triggers check") >> quarterly_container
    weekly_scheduler >> Edge(label="triggers check") >> weekly_container
    secrets_manager >> [quarterly_container, weekly_container]
    [quarterly_container, weekly_container] - pipeline_role >> Edge(label="Logs & Metrics", minlen="1") >> [logs_metrics, cloudwatchalarms]
    logs_metrics >> cloudwatchlogs
    cloudwatchalarms >> email_notification
    [quarterly_sources, weekly_sources] >> preflight >> Edge(label="write raw") >> raw