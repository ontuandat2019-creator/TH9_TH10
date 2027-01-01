import os, time, pendulum, requests
from airflow.decorators import dag,task

@dag(schedule="5 0 * * *",start_date=pendulum.datetime(2024,1,1,tz="Asia/Ho_Chi_Minh"),
     catchup=False,max_active_runs=1)
def hd10():
    @task(retries=1)
    def snapshot():
        r=requests.post("http://bi:8765/refresh",timeout=1800)
        r.raise_for_status()
        print("Rows",r.text)

    @task
    def powerbi():
        if os.getenv("POWERBI_ENABLED")!="1":
            from airflow.exceptions import AirflowSkipException
            raise AirflowSkipException("Local only")
        env=os.environ
        tenant=env["TENANT_ID"]
        r=requests.post(f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data=dict(grant_type="client_credentials",client_id=env["CLIENT_ID"],
                      client_secret=env["CLIENT_SECRET"],scope="https://analysis.windows.net/powerbi/api/.default"),timeout=30)
        r.raise_for_status()
        headers={"Authorization":"Bearer "+r.json()["access_token"]}
        url="https://api.powerbi.com/v1.0/myorg/groups/{}/datasets/{}/refreshes".format(env["GROUP_ID"],env["DATASET_ID"])
        r=requests.post(url,headers=headers,json={},timeout=60)
        r.raise_for_status()
        rid=r.headers.get("Location","").rstrip("/").split("/")[-1] or r.headers.get("x-ms-request-id")
        if not rid:
            raise RuntimeError("Refresh accepted, missing request ID. Check refresh history.")
        for _ in range(90):
            time.sleep(20)
            h=requests.get(url,params={"$top":20},headers=headers,timeout=30)
            h.raise_for_status()
            for item in h.json()["value"]:
                if item.get("requestId")==rid:
                    status=item["status"]
                    if status=="Completed":
                        return status
                    if status in ("Failed","Disabled","Cancelled"):
                        raise RuntimeError(status)
        raise TimeoutError("Check Power BI refresh history")
    snapshot() >> powerbi()
hd10()
