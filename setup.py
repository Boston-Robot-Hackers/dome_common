from setuptools import find_packages, setup

package_name = "dome_common"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    # colcon test runs pytest only if it is declared here.
    extras_require={"test": ["pytest"]},
    zip_safe=True,
    maintainer="pitosalas",
    maintainer_email="pitosalas@gmail.com",
    description="Plain Python shared by the DOME packages.",
    license="MIT",
)
