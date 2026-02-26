import yaml
from core.camera.ip_camera import IPCamera
from core.camera.zoom_controller import ZoomController

class CameraManager:
    def __init__(self, config_path='config/cameras.yaml'):
        self.cameras = {}
        self.zoom_controller = ZoomController()
        self.load_config(config_path)
    
    def load_config(self, config_path):
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            for cam_config in config.get('cameras', []):
                if cam_config.get('active', True):
                    classroom_id = cam_config['classroom_id']
                    self.cameras[classroom_id] = {
                        'url': cam_config['url'],
                        'angle': cam_config.get('angle', 0),
                        'classroom_number': cam_config['classroom_number'],
                        'camera': None
                    }
        except Exception as e:
            print(f"Error loading camera config: {e}")
    
    def get_camera(self, classroom_id):
        if classroom_id not in self.cameras:
            return None
        
        cam_info = self.cameras[classroom_id]
        
        if cam_info['camera'] is None or not cam_info['camera'].is_opened():
            try:
                cam_info['camera'] = IPCamera(cam_info['url'])
            except Exception as e:
                print(f"Failed to connect camera {classroom_id}: {e}")
                return None
        
        return cam_info['camera']
    
    def capture_frame(self, classroom_id):
        camera = self.get_camera(classroom_id)
        if camera:
            return camera.read()
        return None
    
    def capture_with_zoom(self, classroom_id, num_frames=2):
        camera = self.get_camera(classroom_id)
        if camera:
            return self.zoom_controller.capture_with_zoom(camera, num_frames)
        return []
    
    def release_all(self):
        for cam_info in self.cameras.values():
            if cam_info['camera']:
                cam_info['camera'].release()
    # Add this method to CameraManager in core/camera/camera_manager.py

    def release_camera(self, classroom_id):
        if classroom_id in self.cameras:
            cam_info = self.cameras[classroom_id]
            if cam_info['camera']:
                cam_info['camera'].release()
                cam_info['camera'] = None
                print(f"[CAMERA] Released camera for classroom {classroom_id}")