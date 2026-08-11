from migration_intelligence.services.architecture import (
    detect_integration_points,
    detect_mvc_style,
    discover_architecture,
    identify_from_filename,
    identify_java_architecture,
    identify_javascript_architecture,
    identify_python_architecture,
)


class TestIdentifyFromFilename:
    def test_controller_file(self):
        obs = identify_from_filename("controllers/user_controller.py")
        names = {o.name for o in obs}
        assert "Controller" in names

    def test_service_file(self):
        obs = identify_from_filename("services/auth_service.py")
        names = {o.name for o in obs}
        assert "Service" in names

    def test_repository_file(self):
        obs = identify_from_filename("repositories/user_repo.py")
        names = {o.name for o in obs}
        assert "Repository" in names

    def test_model_file(self):
        obs = identify_from_filename("models/user.py")
        names = {o.name for o in obs}
        assert "Model" in names

    def test_config_file(self):
        obs = identify_from_filename("config/database.py")
        names = {o.name for o in obs}
        assert "Configuration" in names

    def test_utility_file(self):
        obs = identify_from_filename("utils/helpers.py")
        names = {o.name for o in obs}
        assert "Utility" in names

    def test_middleware_file(self):
        obs = identify_from_filename("middleware/auth.py")
        names = {o.name for o in obs}
        assert "Middleware" in names

    def test_router_file(self):
        obs = identify_from_filename("routes/api_router.js")
        names = {o.name for o in obs}
        assert "Router" in names

    def test_dto_file(self):
        obs = identify_from_filename("dtos/user_dto.py")
        names = {o.name for o in obs}
        assert "DTO" in names

    def test_module_path_extracted(self):
        obs = identify_from_filename("src/controllers/user_controller.py")
        modules = [o.name for o in obs if o.observation_type == "module"]
        assert "src/controllers" in modules

    def test_none_source(self):
        obs = identify_from_filename(None)
        assert obs == []

    def test_flat_file_no_module(self):
        obs = identify_from_filename("main.py")
        modules = [o.name for o in obs if o.observation_type == "module"]
        assert len(modules) == 0


class TestDetectMvcStyle:
    def test_mvc_detected_from_path(self):
        content = "// controller code"
        obs = detect_mvc_style("controllers/user_controller.py", content)
        styles = [o.name for o in obs if o.observation_type == "style"]
        assert len(styles) >= 1

    def test_layered_architecture_detected(self):
        content = "import something\n"
        obs = detect_mvc_style("services/auth_service.py", content)
        styles = [o.name for o in obs if o.observation_type == "style"]
        assert any("Layered" in s for s in styles)

    def test_none_source(self):
        obs = detect_mvc_style(None, "content")
        assert obs == []


class TestIdentifyPythonArchitecture:
    def test_flask_detected(self):
        content = "app = Flask(__name__)"
        obs = identify_python_architecture(content, "app.py")
        names = {o.name for o in obs}
        assert "Flask" in names

    def test_fastapi_detected(self):
        content = "app = FastAPI()"
        obs = identify_python_architecture(content, "app.py")
        names = {o.name for o in obs}
        assert "FastAPI" in names

    def test_blueprint_detected(self):
        content = "bp = Blueprint('auth', __name__)"
        obs = identify_python_architecture(content, "routes.py")
        names = {o.name for o in obs}
        assert "Blueprint" in names

    def test_service_class_detected(self):
        content = "class UserService:"
        obs = identify_python_architecture(content, "user_service.py")
        names = {o.name for o in obs}
        assert "Service Layer" in names

    def test_repository_class_detected(self):
        content = "class UserRepository:"
        obs = identify_python_architecture(content, "user_repo.py")
        names = {o.name for o in obs}
        assert "Repository Layer" in names

    def test_import_modules_extracted(self):
        content = "from flask import Flask\nfrom sqlalchemy import create_engine"
        obs = identify_python_architecture(content, "app.py")
        modules = {o.name for o in obs if o.observation_type == "module"}
        assert "flask" in modules
        assert "sqlalchemy" in modules

    def test_empty_content(self):
        obs = identify_python_architecture("", "app.py")
        assert obs == []


class TestIdentifyJavaArchitecture:
    def test_package_detected(self):
        content = "package com.example.userservice;"
        obs = identify_java_architecture(content, "UserController.java")
        modules = {o.name for o in obs if o.observation_type == "module"}
        assert "com.example.userservice" in modules

    def test_rest_controller_annotation(self):
        content = "@RestController\npublic class UserController {"
        obs = identify_java_architecture(content, "UserController.java")
        names = {o.name for o in obs}
        assert "REST Controller" in names

    def test_service_annotation(self):
        content = "@Service\npublic class UserService {"
        obs = identify_java_architecture(content, "UserService.java")
        names = {o.name for o in obs}
        assert "Service" in names

    def test_repository_annotation(self):
        content = "@Repository\npublic interface UserRepository {"
        obs = identify_java_architecture(content, "UserRepository.java")
        names = {o.name for o in obs}
        assert "Repository" in names

    def test_spring_boot_application(self):
        content = "@SpringBootApplication\npublic class Application {"
        obs = identify_java_architecture(content, "Application.java")
        names = {o.name for o in obs}
        assert "Spring Boot Application" in names

    def test_jpa_repository_detected(self):
        content = "public interface UserRepository extends JpaRepository<User, Long> {"
        obs = identify_java_architecture(content, "UserRepository.java")
        names = {o.name for o in obs}
        assert "Data Access Layer" in names

    def test_empty_content(self):
        obs = identify_java_architecture("", "App.java")
        assert obs == []


class TestIdentifyJavaScriptArchitecture:
    def test_express_detected(self):
        content = "const app = express();"
        obs = identify_javascript_architecture(content, "server.js")
        names = {o.name for o in obs}
        assert "Express" in names

    def test_express_router_detected(self):
        content = "const router = express.Router();"
        obs = identify_javascript_architecture(content, "routes.js")
        names = {o.name for o in obs}
        assert "Express Router" in names

    def test_rest_api_detected(self):
        content = "app.get('/users', handler);"
        obs = identify_javascript_architecture(content, "server.js")
        names = {o.name for o in obs}
        assert "REST API" in names

    def test_module_exports_detected(self):
        content = "module.exports = { handler };"
        obs = identify_javascript_architecture(content, "handler.js")
        names = {o.name for o in obs}
        assert "Module Export" in names

    def test_empty_content(self):
        obs = identify_javascript_architecture("", "app.js")
        assert obs == []


class TestDetectIntegrationPoints:
    def test_http_endpoint_detected(self):
        content = 'url = "https://api.example.com/v1/users"'
        obs = detect_integration_points(content, "config.py")
        names = {o.name for o in obs}
        assert "HTTP Endpoint" in names
        assert obs[0].confidence == "medium"

    def test_database_connection_detected(self):
        content = "engine = create_engine('postgresql://localhost/db')"
        obs = detect_integration_points(content, "db.py")
        names = {o.name for o in obs}
        assert "Database Connection" in names

    def test_redis_detected(self):
        content = "cache = redis.Redis(host='localhost')"
        obs = detect_integration_points(content, "cache.py")
        names = {o.name for o in obs}
        assert "Message Queue / Cache" in names

    def test_http_client_detected(self):
        content = "response = requests.get('https://example.com')"
        obs = detect_integration_points(content, "client.py")
        names = {o.name for o in obs}
        assert "HTTP Client" in names

    def test_empty_content(self):
        obs = detect_integration_points("", "app.py")
        assert obs == []


class TestDiscoverArchitecture:
    def test_python_flask_app(self):
        content = """
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

class UserService:
    pass

class UserController:
    pass
"""
        result = discover_architecture(
            content=content,
            artifact_category="source",
            source_reference="controllers/user_controller.py",
        )
        obs_names = {o.name for o in result.observations}
        assert "Controller" in obs_names
        assert "Flask" in obs_names
        assert "Service Layer" in obs_names
        assert "Controller Layer" in obs_names
        assert result.artifact_category == "source"

    def test_java_spring_app(self):
        content = """
package com.example.userservice;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.beans.factory.annotation.Autowired;

@RestController
public class UserController {
    @Autowired
    private UserService userService;
}
"""
        result = discover_architecture(
            content=content,
            artifact_category="source",
            source_reference="UserController.java",
        )
        obs_names = {o.name for o in result.observations}
        assert "REST Controller" in obs_names
        assert "com.example.userservice" in {
            o.name for o in result.observations if o.observation_type == "module"
        }

    def test_javascript_express_app(self):
        content = """
const express = require('express');
const app = express();
app.get('/users', handler);
module.exports = app;
"""
        result = discover_architecture(
            content=content,
            artifact_category="source",
            source_reference="server.js",
        )
        obs_names = {o.name for o in result.observations}
        assert "Express" in obs_names
        assert "REST API" in obs_names
        assert "Module Export" in obs_names

    def test_no_source_reference(self):
        content = "some content"
        result = discover_architecture(
            content=content,
            artifact_category="source",
        )
        assert result.source_reference is None
        assert result.observations == []

    def test_empty_content(self):
        result = discover_architecture(
            content="",
            artifact_category="source",
            source_reference="app.py",
        )
        assert result.discovered_at is not None

    def test_integration_points_included(self):
        content = """
import requests
response = requests.get('https://api.example.com')
"""
        result = discover_architecture(
            content=content,
            artifact_category="source",
            source_reference="services/data_service.py",
        )
        obs_names = {o.name for o in result.observations}
        assert "Service" in obs_names
        assert "HTTP Client" in obs_names
        assert "HTTP Endpoint" in obs_names
