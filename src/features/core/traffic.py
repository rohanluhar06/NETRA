from collections.abc import Sequence

from features.window import FeatureWindow
from schema import FeatureStatus, NETRAEvent


class CoreTrafficFeatures:
    """Extracts basic traffic-volume and diversity features from NETRA events."""

    def extract(
        self,
        events: Sequence[NETRAEvent],
        window: FeatureWindow | None = None,
    ) -> dict[str, object]:
        if window is None:
            window = FeatureWindow(duration_seconds=1)

        packet_count = self._packet_count(events)
        byte_count = self._byte_count(events)
        flow_count = self._flow_count(events)

        return {
            "flow_count": flow_count,
            "packet_count": packet_count,
            "byte_count": byte_count,
            "flow_rate": self._rate(flow_count, window),
            "packet_rate": self._rate(packet_count, window),
            "byte_rate": self._rate(byte_count, window),
            "unique_source_ips": self._unique_source_ips(events),
            "unique_destination_ips": self._unique_destination_ips(events),
            "unique_source_ports": self._unique_source_ports(events),
            "unique_destination_ports": self._unique_destination_ports(events),
            "tcp_syn_count": self._tcp_syn_count(events),
            "tcp_rst_count": self._tcp_rst_count(events),
        }

    @staticmethod
    def _flow_count(events: Sequence[NETRAEvent]) -> int:
        return len(events)

    @staticmethod
    def _packet_count(events: Sequence[NETRAEvent]) -> int | None:
        values = [
            event.packet_count.value
            for event in events
            if event.packet_count is not None
            and event.packet_count.status == FeatureStatus.AVAILABLE
        ]

        if not values:
            return None

        return sum(values)

    @staticmethod
    def _byte_count(events: Sequence[NETRAEvent]) -> int | None:
        values = [
            event.byte_count.value
            for event in events
            if event.byte_count is not None
            and event.byte_count.status == FeatureStatus.AVAILABLE
        ]

        if not values:
            return None

        return sum(values)

    @staticmethod
    def _rate(
        value: int | None,
        window: FeatureWindow,
    ) -> float | None:
        if value is None:
            return None

        if window.duration_seconds <= 0:
            raise ValueError("Window duration must be greater than zero.")

        return value / window.duration_seconds

    @staticmethod
    def _unique_source_ips(events: Sequence[NETRAEvent]) -> int:
        return len(
            {
                event.src_ip
                for event in events
                if event.src_ip
            }
        )

    @staticmethod
    def _unique_destination_ips(events: Sequence[NETRAEvent]) -> int:
        return len(
            {
                event.dst_ip
                for event in events
                if event.dst_ip
            }
        )

    @staticmethod
    def _unique_source_ports(events: Sequence[NETRAEvent]) -> int:
        return len(
            {
                event.src_port
                for event in events
                if event.src_port is not None
            }
        )

    @staticmethod
    def _unique_destination_ports(events: Sequence[NETRAEvent]) -> int:
        return len(
            {
                event.dst_port
                for event in events
                if event.dst_port is not None
            }
        )
    @staticmethod
    def _tcp_syn_count(events: Sequence[NETRAEvent]) -> int | None:
        values = [
            event.tcp_syn_count.value
            for event in events
            if event.tcp_syn_count is not None
            and event.tcp_syn_count.status == FeatureStatus.AVAILABLE
        ]

        if not values:
            return None

        return sum(values)

    @staticmethod
    def _tcp_rst_count(events: Sequence[NETRAEvent]) -> int | None:
        values = [
            event.tcp_rst_count.value
            for event in events
            if event.tcp_rst_count is not None
            and event.tcp_rst_count.status == FeatureStatus.AVAILABLE
        ]

        if not values:
            return None

        return sum(values)