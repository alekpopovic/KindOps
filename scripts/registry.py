import base64
import json
from config import STATE, private, require, save_once
from harbor import HOST, api
from resources import namespace, secret


def docker_config(user,password):
    auth = base64.b64encode((user+":"+password).encode()).decode()
    return json.dumps({"auths":{HOST:{"auth":auth}}}).encode()


def robot(name,ns,actions):
    path = STATE/(name+".json")
    if not path.exists():
        permission = dict(kind="project",namespace="lab",access=[
            dict(resource="repository",action=a) for a in actions])
        result = api("robots","POST",dict(name=name,level="project",duration=30,
                     description="KindOps "+ns,permissions=[permission]),(201,))
        require(result["secret"] and result["name"],"Robot creation failed")
        save_once(path.name,docker_config(result["name"],result["secret"]))
    data = private(path).read_bytes()
    require(list(json.loads(data)["auths"])==[HOST],"Unexpected Docker authority")
    namespace(ns)
    secret(ns,name,{".dockerconfigjson":data},"kubernetes.io/dockerconfigjson")


if __name__ == "__main__":
    if not api("projects?name=lab"):
        api("projects","POST",dict(project_name="lab",public=False),(201,))
    require(api("projects/lab")["metadata"]["public"]=="false","Refusing public lab project")
    robot("lab-builder","ci",["pull","push"])
    robot("lab-reader","demo",["pull"])
    print("OK private lab and separate registry accounts")
