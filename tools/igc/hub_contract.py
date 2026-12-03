"""Shared offline Hub diagnostic contracts; no tensor runtime import."""

def validate_launcher_env(env):
    # Actual selected launcher, strata-hub.bat:131-132. Profile JSON alone does
    # not carry these settings; refusing here avoids allocating on the wrong GPU.
    if env.get('CUDA_VISIBLE_DEVICES')!='1,0' or env.get('CUDA_DEVICE_ORDER','')!='':
        raise ValueError('output collector requires selected Hub launcher CUDA_VISIBLE_DEVICES=1,0 and default CUDA_DEVICE_ORDER')
