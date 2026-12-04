import json, numpy as np, cv2
U="/root/.claude/uploads/fab92d7f-bb86-5aff-9f79-f7a3de782fe4/"
files=["a8902b03-image.jpg","0df8f180-image.jpg","ce7994fd-image.jpg","5beb61a0-image.jpg","f4a989aa-image.jpg"]
Q=json.load(open("v4/quads.json"))
OW,OH=620,1000
for i,(f,q) in enumerate(zip(files,Q),1):
    im=cv2.imread(U+f)
    q=np.float32(q); c=q.mean(0); q=c+(q-c)*0.975   # inset to avoid floor slivers
    M=cv2.getPerspectiveTransform(q,np.float32([[0,0],[OW,0],[OW,OH],[0,OH]]))
    out=cv2.warpPerspective(im,M,(OW,OH),flags=cv2.INTER_AREA)
    cv2.imwrite(f"v4/cut/r{i}.png",out)
row=np.hstack([cv2.resize(cv2.imread(f"v4/cut/r{i}.png"),(248,400)) for i in range(1,6)])
cv2.imwrite("v4/cut/rect.jpg",row)
