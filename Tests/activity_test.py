"""Status progress, nested work, responsiveness and cleanup after failure."""
from studio_activity import busy
from PySide6 import QtTest

def run(w):
    a=w.activity
    assert not a.jobs
    @busy('Long operation/عملية طويلة')
    def fail(w):
        assert a.isVisible()
        a.step(1,3)
        assert a.bar.value()==1 and '1/3' in a.text.text()
        token=a.start('Test/اختبار')
        assert len(a.jobs)==2
        a.end(token)
        assert a.bar.maximum()==3
        QtTest.QTest.qWait(5600)
        assert w.t('Waiting for engine/في انتظار المحرك') in a.text.text()
        raise ValueError('synthetic')
    try:fail(w)
    except ValueError as e:assert str(e)=='synthetic'
    else:raise AssertionError('Swallowed exception')
    assert not a.jobs and a.isHidden()
    print('PASS END')
