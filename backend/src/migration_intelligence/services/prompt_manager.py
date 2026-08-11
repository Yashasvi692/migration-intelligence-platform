from __future__ import annotations

import re
import uuid

from migration_intelligence.schemas.prompt import (
    PromptTemplate,
    PromptVersion,
    RenderedPrompt,
)


class PromptRepository:
    def __init__(self):
        self._templates: dict[str, PromptTemplate] = {}
        self._versions: dict[str, list[PromptVersion]] = {}

    def register(self, template: PromptTemplate) -> str:
        pid = template.id or str(uuid.uuid4())
        t = PromptTemplate(
            id=pid,
            name=template.name,
            template=template.template,
            variables=template.variables or self._extract_variables(template.template),
            version=template.version or "1.0",
            description=template.description,
        )
        self._templates[pid] = t

        if pid not in self._versions:
            self._versions[pid] = []
        self._versions[pid].append(
            PromptVersion(
                version_id=str(uuid.uuid4()),
                prompt_id=pid,
                version=t.version,
                template=t.template,
                variables=t.variables,
            )
        )
        return pid

    def get(self, prompt_id: str) -> PromptTemplate | None:
        return self._templates.get(prompt_id)

    def get_by_name(self, name: str) -> PromptTemplate | None:
        for t in self._templates.values():
            if t.name == name:
                return t
        return None

    def list_all(self) -> list[PromptTemplate]:
        return list(self._templates.values())

    def get_versions(self, prompt_id: str) -> list[PromptVersion]:
        return self._versions.get(prompt_id, [])

    def rollback(self, prompt_id: str, version: str) -> PromptTemplate | None:
        versions = self._versions.get(prompt_id, [])
        for v in versions:
            if v.version == version:
                t = self._templates[prompt_id]
                old_template = t.model_copy(deep=True)
                self._templates[prompt_id] = PromptTemplate(
                    id=t.id,
                    name=t.name,
                    template=v.template,
                    variables=v.variables,
                    version=version,
                    description=t.description,
                )
                return self._templates[prompt_id]
        return None

    @staticmethod
    def _extract_variables(template: str) -> list[str]:
        return list(set(re.findall(r"\{(\w+)\}", template)))


class PromptRenderer:
    def render(self, template: PromptTemplate, variables: dict) -> RenderedPrompt:
        content = template.template
        missing: list[str] = []
        used: dict[str, str] = {}

        for var in template.variables:
            val = variables.get(var)
            if val is not None:
                content = content.replace(f"{{{var}}}", str(val))
                used[var] = str(val)
            else:
                missing.append(var)

        return RenderedPrompt(
            prompt_id=template.id,
            content=content,
            variables_used=used,
            missing_variables=missing,
        )
