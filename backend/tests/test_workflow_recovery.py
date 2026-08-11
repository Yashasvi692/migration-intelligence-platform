from migration_intelligence.services.workflow_recovery import (
    RecoveryConfig,
    RecoveryStrategy,
    WorkflowRecovery,
)


class TestWorkflowRecovery:
    def test_execute_success(self):
        recovery = WorkflowRecovery()

        async def success_handler(**kwargs):
            return {"result": "ok"}

        import asyncio

        result = asyncio.run(recovery.execute_with_recovery(success_handler))
        assert result.success is True
        assert result.attempts == 1

    def test_execute_recovery_success(self):
        strategy = RecoveryStrategy(
            config=RecoveryConfig(max_retries=2, retry_delay_seconds=0.01)
        )
        recovery = WorkflowRecovery(strategy)
        attempt_count = 0

        async def fail_then_succeed(**kwargs):
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 2:
                raise ValueError("Temporary failure")
            return {"result": "ok"}

        import asyncio

        result = asyncio.run(recovery.execute_with_recovery(fail_then_succeed))
        assert result.success is True
        assert result.attempts == 2

    def test_execute_all_fail(self):
        strategy = RecoveryStrategy(
            config=RecoveryConfig(max_retries=1, retry_delay_seconds=0.01)
        )
        recovery = WorkflowRecovery(strategy)

        async def always_fail(**kwargs):
            raise RuntimeError("Permanent failure")

        import asyncio

        result = asyncio.run(recovery.execute_with_recovery(always_fail))
        assert result.success is False
        assert result.last_error == "Permanent failure"
        assert result.attempts == 2

    def test_can_recover(self):
        recovery = WorkflowRecovery()
        assert recovery.can_recover("temporary error") is True
        assert recovery.can_recover("not found") is False
        assert recovery.can_recover("invalid request") is False
        assert recovery.can_recover("unauthorized access") is False

    def test_delay_strategies(self):
        strategy = RecoveryStrategy(
            config=RecoveryConfig(
                retry_policy="fixed", retry_delay_seconds=0.5, jitter=False
            )
        )
        assert strategy.get_delay(0) == 0.5
        assert strategy.get_delay(1) == 0.5

        strategy = RecoveryStrategy(
            config=RecoveryConfig(
                retry_policy="exponential",
                retry_delay_seconds=1.0,
                exponential_base=2.0,
                jitter=False,
            )
        )
        assert strategy.get_delay(0) == 1.0
        assert strategy.get_delay(1) == 2.0
        assert strategy.get_delay(2) == 4.0

        strategy = RecoveryStrategy(
            config=RecoveryConfig(
                retry_policy="linear",
                retry_delay_seconds=0.5,
                jitter=False,
            )
        )
        assert strategy.get_delay(0) == 0.5
        assert strategy.get_delay(1) == 1.0
