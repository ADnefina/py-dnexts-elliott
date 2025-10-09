from utils.sys_util import SysUtil


def test_current_class_name():
    class TempClass:
        @staticmethod
        def get_staticmethod_current_class_name():
            return SysUtil.current_class_name()

        @staticmethod
        def get_staticmethod_current_method_name():
            return SysUtil.current_method_name()

    temp_class_name = TempClass.get_staticmethod_current_class_name()
    assert "SysUtil" == temp_class_name
    assert "TempClass" != temp_class_name

    temp_method_name = TempClass.get_staticmethod_current_method_name()
    assert "get_staticmethod_current_method_name" == temp_method_name

    temp_class_and_method_name = (
        f"{ TempClass.get_staticmethod_current_class_name() }.{ TempClass.get_staticmethod_current_method_name() }"
    )
    assert "SysUtil.get_staticmethod_current_method_name" == temp_class_and_method_name
