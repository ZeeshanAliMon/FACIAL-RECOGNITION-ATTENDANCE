import yaml

def get_person_detector(config_path='config/config.yaml'):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    detector_type = config.get('detection', {}).get('person_detector', 'yolo')
    
    if detector_type == 'openvino':
        from core.detection.person_detector_openvino import PersonDetectorOpenVINO
        model_path = config.get('detection', {}).get('person_model_openvino', 'models/person-detection-0202.xml')
        conf = config.get('detection', {}).get('person_conf_openvino', 0.5)
        
        print(f"[FACTORY] Using OpenVINO person detector: {model_path}")
        return PersonDetectorOpenVINO(model_path=model_path, conf=conf)
    
    else:
        from core.detection.person_tracker import PersonTracker
        model_path = config.get('detection', {}).get('person_model', 'models/yolov8n.pt')
        conf = config.get('detection', {}).get('person_conf', 0.5)
        
        print(f"[FACTORY] Using YOLO person tracker: {model_path}")
        return PersonTracker(model_path=model_path, conf=conf)