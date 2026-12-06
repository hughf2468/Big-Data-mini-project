import os
import s3fs


#define filesystem object
fs = s3fs.S3FileSystem(
    key=os.environ["S3_KEY"],
    secret=os.environ["S3_SECRET"],
    client_kwargs={"endpoint_url": os.environ["S3_ENDPOINT"]},
    config_kwargs={"s3": {"addressing_style": "path"}},
)
#make shared folder if it doesn't yet exist.
#shareddata to match before.
fs.makedirs("shareddata", exist_ok=True)