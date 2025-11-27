import numpy as np
import argparse
import cv2
import os
from pycoral.adapters.common import input_size
from pycoral.adapters.detect import get_objects
from pycoral.utils.dataset import read_label_file
from pycoral.utils.edgetpu import make_interpreter
from pycoral.utils.edgetpu import run_inference

def run_inference_C (self,frame_rgb: np.ndarray):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, '..'))
    default_model_dir = os.path.join(root_dir, '01_models')
    default_labels = 'coco_labels.txt'
    helpBibl=(
            'tflite model path',
            'label file path',
            'number of categories with highest score to display',
            'which video source to use.',
            'classifier score threshold',
            'Number of times to run inference',
            'Mean value for input normalization',
            'STD value for input normalization')

    parser = argparse.ArgumentParser()
    parser.add_argument('-l', '--labels',    required=False,help=helpBibl[1],default=os.path.join(default_model_dir,default_labels))
    parser.add_argument('-m', '--model',     required=False,help=helpBibl[0],default=self.model_name)
    parser.add_argument('-i', '--input',     required=False,help=helpBibl[3],default=frame_rgb)
    parser.add_argument('-k', '--top_k',     type=int,      help=helpBibl[2],default=10)
    parser.add_argument('-t', '--threshold', type=float,    help=helpBibl[4],default=self.threshold)
    parser.add_argument('-a', '--input_mean',type=float,    help=helpBibl[6],default=128.0)
    parser.add_argument('-s', '--input_std', type=float,    help=helpBibl[7],default=128.0)
    args = parser.parse_args()
    
    print('Loading {} with {} labels.'.format(args.model, args.labels))
    #Carga el modelo a el modulo de coral
    # interpreter = make_interpreter(*args.model.split('@'))
    interpreter = make_interpreter(args.model)
    interpreter.allocate_tensors()
    labels = read_label_file(args.labels)
    inference_size = input_size(interpreter)
    dsize = (int(inference_size[1]), int(inference_size[0]))
    #Establece el dispositivo de captacion de datos
    cap = cv2.VideoCapture(args.input)
    i=0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        cv2_im = frame
        if i==0:
            #Preparacion del frame
            cv2_im_rgb = cv2.cvtColor(cv2_im, cv2.COLOR_BGR2RGB)
            cv2_im_rgb = cv2.resize(cv2_im_rgb, dsize)
            #Genera la infernecia
            run_inference(interpreter, cv2_im_rgb.tobytes())
            objs = get_objects(interpreter, args.threshold)[:args.top_k]
            cv2_im = append_objs_to_img(cv2_im, inference_size, objs, labels)
            #Cada cuando se ha ce la inferencia
            i=4
        else:
            cv2_im = append_objs_to_img(cv2_im, inference_size, objs, labels)
            i=i-1
        cv2.imshow('frame', cv2_im)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()



if __name__ == '__main__':
    main()