"""
为整个工程提供统一的绝对路径

模块职责：
- 以本文件的物理位置（__file__）为锚点定位项目根目录，与程序启动时的工作目录（cwd）解耦
- get_abs_path() 把项目内的相对路径统一转成绝对路径，供配置加载、日志、向量库等模块使用

导入副作用：无（仅定义函数，不读写文件、不创建目录）
"""
import os


def get_project_root() -> str:
    """
    获取工程所在的根目录

    用 __file__（本文件的物理位置）而不是 os.getcwd() 作锚点：
    无论从哪个目录启动程序，定位结果都稳定一致
    :return: 字符串根目录
    """
    # 当前文件的绝对路径
    current_file = os.path.abspath(__file__)
    # 获取工程的根目录，先获取文件所在的文件夹绝对路径
    current_dir = os.path.dirname(current_file)
    # 获取工程根目录
    # 注意：连续两次 dirname 隐含假设本文件固定在 <项目根>/utils/ 下，
    # 若本文件被移动到更深或更浅的目录，算出的根目录就会出错
    project_root = os.path.dirname(current_dir)

    return project_root


def get_abs_path(relative_path: str) -> str:
    """
    传递相对路径，得到绝对路径

    相对路径一律以项目根目录为基准，例如 get_abs_path("logs") -> <项目根>/logs
    :param relative_path: 相对路径
    :return: 绝对路径
    """
    project_root = get_project_root()
    return os.path.join(project_root, relative_path)


# 手动自测入口：直接运行本文件时打印一个示例绝对路径，用来验证根目录定位是否正确
if __name__ == '__main__':
    print(get_abs_path("config/config.txt"))
