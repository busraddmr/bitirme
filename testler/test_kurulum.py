"""Ortak veri sözleşmesinin içe aktarılabildiğini ve temel kurallarını denetler."""
import pytest
from pydantic import ValidationError

from tedariq.ortak.modeller import Talep, Urun


def test_yazmayan_bilgi_bos_kalir():
    talep = Talep(ham_metin="ilaç lazım")
    assert talep.miktar is None and talep.birim is None


def test_taninmayan_urun_birimi_reddedilir():
    with pytest.raises(ValidationError):
        Urun(kod="x", grup="HIV", ad="A", doz="1", birim="litre")
