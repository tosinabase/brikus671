## 1. Installing python 3.14 and setting the environment
install python3.14

```
sudo apt update
sudo apt upgrade
sudo apt install software-properties-common
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt update
sudo apt install python3.14
python3.14 --version
sudo apt install python3.14-venv python3.14-dev
```
(source https://tecadmin.net/how-to-install-python-3-14-on-ubuntu/)


Create virtual environment (python3.14)
```
python3.14 -m venv venv
source venv/bin/activate
```