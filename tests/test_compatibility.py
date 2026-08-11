import pytest
from migration_intelligence.schemas.compatibility import CompatibilityReport
from migration_intelligence.services.compatibility import (
    analyze_architecture_compatibility,
    analyze_dependency_compatibility,
    analyze_environment_compatibility,
    analyze_technology_compatibility,
    generate_compatibility_report,
)


class TestTechnologyCompatibility:
    @pytest.mark.asyncio
    async def test_known_compatible(self):
        result = await analyze_technology_compatibility("python", "python3")
        assert result.compatible is True
        assert result.confidence == "high"

    @pytest.mark.asyncio
    async def test_known_incompatible(self):
        result = await analyze_technology_compatibility("python2", "python3")
        assert result.compatible is False
        assert result.confidence == "high"

    @pytest.mark.asyncio
    async def test_unknown_technology_defaults_compatible(self):
        result = await analyze_technology_compatibility("unknown_lang", "new_lang")
        assert result.compatible is True
        assert result.confidence == "low"


class TestDependencyCompatibility:
    @pytest.mark.asyncio
    async def test_breaking_change_detected(self):
        result = await analyze_dependency_compatibility(
            "django", source_version="2.2", target_version="3.2"
        )
        assert result.breaking_change is True

    @pytest.mark.asyncio
    async def test_no_breaking_change(self):
        result = await analyze_dependency_compatibility(
            "django", source_version="3.2", target_version="4.0"
        )
        assert result.compatible is True

    @pytest.mark.asyncio
    async def test_unknown_dep_is_compatible(self):
        result = await analyze_dependency_compatibility("some_package")
        assert result.compatible is True


class TestArchitectureCompatibility:
    @pytest.mark.asyncio
    async def test_monolith_gets_warning(self):
        result = await analyze_architecture_compatibility("monolith")
        assert result.compatible is True
        assert len(result.notes) > 0

    @pytest.mark.asyncio
    async def test_modern_pattern_is_supported(self):
        result = await analyze_architecture_compatibility("microservices")
        assert result.compatible is True

    @pytest.mark.asyncio
    async def test_unknown_pattern(self):
        result = await analyze_architecture_compatibility("custom_pattern")
        assert result.compatible is True


class TestEnvironmentCompatibility:
    @pytest.mark.asyncio
    async def test_matching_versions(self):
        result = await analyze_environment_compatibility(
            "python", source_value="3.9", target_value="3.9"
        )
        assert result.compatible is True

    @pytest.mark.asyncio
    async def test_different_versions(self):
        result = await analyze_environment_compatibility(
            "python", source_value="3.8", target_value="3.11"
        )
        assert result.compatible is True


class TestCompatibilityReport:
    @pytest.mark.asyncio
    async def test_generates_full_report(self):
        report = await generate_compatibility_report(
            "python2",
            "python3",
            dependencies=[
                {"name": "django", "source_version": "2.2", "target_version": "3.2"}
            ],
            architecture_patterns=["monolith"],
            runtimes=[
                {"name": "python", "source_value": "2.7", "target_value": "3.11"}
            ],
        )
        assert isinstance(report, CompatibilityReport)
        assert len(report.technology_results) == 1
        assert len(report.dependency_results) == 1
        assert len(report.architecture_results) == 1
        assert len(report.environment_results) == 1

    @pytest.mark.asyncio
    async def test_blocking_issues_populated(self):
        report = await generate_compatibility_report("python2", "python3")
        assert len(report.blocking_issues) > 0
        assert report.overall_compatible is False

    @pytest.mark.asyncio
    async def test_compatible_no_blocking(self):
        report = await generate_compatibility_report("python", "python3")
        assert report.overall_compatible is True
