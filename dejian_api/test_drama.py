import requests, time, random, json, urllib3
urllib3.disable_warnings()

ts = int(time.time()*1000)
params = {
    'play_id': '54013385', 'start_id': '1', 'end_id': '9999',
    'privacy_policy': 'true',
    'p1': str(ts)+str(random.randint(100000,999999)),
    'p2':'124298','p3':'25295056','p4':'501656','p5':'16',
    'p7':'4f2cee7154bc8730','p9':'460000','p16':'PGAM10',
    'p21':'3','p22':'12','p24':'0','p25':'25295256','p29':'zy4248ba',
    'p31':'4f2cee7154bc8730','p33':'com.chaozh.iReader.dj',
    'p34':'navigation_gesture_on','pc':'10','rgt':'7',
    'usr':'j251544021','zyeid':'619c2e2d-eafd-486c-87bf-178f0e9b0182',
}
r = requests.post('http://localhost:5000/sign',
    json={'path':'/bookstore/short_play/v1/episode_list/for_dj','params':params}, timeout=10)
sd = r.json()
headers = {
    'Host':'api-dj.palmestore.com','User-Agent':'Dalvik/2.1.0',
    'X-AppId':'zy4248ba','X-SIG-Timestamp':str(sd['timestamp']),
    'X-SIG-Alg':'RSA-SHA256','X-SIG-Sign':sd['sign'],
    'X-SIG-Ver':'v1.1','X-SIG-Sec':sd['sec'],
}
r2 = requests.get('https://api-dj.palmestore.com/bookstore/short_play/v1/episode_list/for_dj',
    params=params, headers=headers, timeout=15, verify=False)
data = r2.json()
body = data['body']
eps = body['episode_list']
print(f"HTTP 200")
print(f"name: {body['name']}")
print(f"target_count: {body['target_count']}")
print(f"episodes returned: {len(eps)}")
print(f"first: order={eps[0]['order']}, name={eps[0]['name']}")
print(f"last:  order={eps[-1]['order']}, name={eps[-1]['name']}")
