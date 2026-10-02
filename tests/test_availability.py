from availability.mask import FeatureAvailabilityMask
from schema.feature import FeatureStatus


def test_set_and_get_feature_status():
    mask = FeatureAvailabilityMask()

    mask.set_status("packet_rate", FeatureStatus.AVAILABLE)

    assert mask.get_status("packet_rate") == FeatureStatus.AVAILABLE


def test_missing_feature_is_not_available():
    mask = FeatureAvailabilityMask()

    mask.set_status("iat_mean", FeatureStatus.MISSING)

    assert mask.is_missing("iat_mean")
    assert not mask.is_available("iat_mean")


def test_availability_mask_preserves_multiple_statuses():
    mask = FeatureAvailabilityMask()

    mask.set_status("packet_rate", FeatureStatus.AVAILABLE)
    mask.set_status("iat_mean", FeatureStatus.MISSING)
    mask.set_status("dns_entropy", FeatureStatus.NOT_APPLICABLE)
    mask.set_status("tcp_syn_count", FeatureStatus.INVALID)

    statuses = mask.as_dict()

    assert statuses["packet_rate"] == FeatureStatus.AVAILABLE
    assert statuses["iat_mean"] == FeatureStatus.MISSING
    assert statuses["dns_entropy"] == FeatureStatus.NOT_APPLICABLE
    assert statuses["tcp_syn_count"] == FeatureStatus.INVALID