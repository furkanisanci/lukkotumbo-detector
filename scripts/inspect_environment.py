import platform
import shutil
import sys
from common import write_json

def main():
    import argparse
    import psutil
    import torch
    import ultralytics
    p=argparse.ArgumentParser(); p.add_argument('--output',required=True); a=p.parse_args()
    gpu=[]
    for i in range(torch.cuda.device_count()):
        prop=torch.cuda.get_device_properties(i)
        gpu.append({'index':i,'name':prop.name,'vram_bytes':prop.total_memory})
    cuda_test=None
    if torch.cuda.is_available():
        x=torch.ones((8,8),device='cuda'); cuda_test=float((x@x).sum().item())
    memory=psutil.virtual_memory(); disk=shutil.disk_usage('.')
    write_json(a.output,{'python':sys.version,'executable':sys.executable,'platform':platform.platform(),
        'torch':torch.__version__,'ultralytics':ultralytics.__version__,'torch_cuda_runtime':torch.version.cuda,
        'cuda_available':torch.cuda.is_available(),'cuda_matmul_sum':cuda_test,'gpus':gpu,
        'ram_total_bytes':memory.total,'ram_available_bytes':memory.available,'disk_free_bytes':disk.free})

if __name__=='__main__': main()
