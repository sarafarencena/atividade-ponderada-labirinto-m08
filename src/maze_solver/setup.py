from setuptools import find_packages, setup

setup(
    name='maze_solver',
    version='0.1.0',
    packages=find_packages(),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/maze_solver']),
        ('share/maze_solver', ['package.xml']),
    ],
    install_requires=['setuptools'],
    entry_points={'console_scripts': ['maze_solver = maze_solver.cli:main']},
)
