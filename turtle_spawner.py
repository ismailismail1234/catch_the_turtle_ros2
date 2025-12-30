#!/usr/bin/env python3
import math
import rclpy
from rclpy.node import Node
from turtlesim.srv import Spawn
from functools import partial
from my_robot_interfaces.msg import Turtle, TurtleArray
from my_robot_interfaces.srv import CatchTurtle
from turtlesim.srv import Kill


class TurtleSpawnerNode(Node): # MODIFY NAME
    def __init__(self):
        super().__init__("turtle_spawner") 
        self.tut_counter= 1 
        self.spawn_client_ = self.create_client(Spawn, '/spawn')
        self.spawn_timer = self.create_timer(0.8, self.spawn_turtles)
        self.live_turtles_publisher_ = self.create_publisher(
            TurtleArray, 'live_turtles', 10)
        self.alive_turts=[]
        self.catch_turtle_service_ = self.create_service(
            CatchTurtle,
            'catch_turtle',
            self.catch_turtle_callback
        )
        self.kill_client_ = self.create_client(Kill, '/kill')   

    def catch_turtle_callback(self, request, response):
        self.call_kill_service(request.name)
        response.success = True
        return response
    def pub_alive_turtles(self):
        msg = TurtleArray()
        msg.turtles= self.alive_turts
        self.live_turtles_publisher_.publish(msg)



    def spawn_turtles(self):
        import random
        self.tut_counter +=1
        turtle_name = f'turtle_{self.tut_counter}'
        x = random.uniform(0.0, 11.0)
        y = random.uniform(0.0, 11.0)
        theta = random.uniform(0.0 , 2*math.pi)
        self.call_spawn_service(turtle_name, x, y, theta)
      
    def call_spawn_service(self, turtle_name ,x,y,theta):
        while not self.spawn_client_.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')

            
        request = Spawn.Request()
        request.name = turtle_name
        request.x = x
        request.y = y
        request.theta = theta 
        future = self.spawn_client_.call_async(request)
        future.add_done_callback(
            partial(self.callback_spawn_service,request=request))

    def callback_spawn_service(self, future, request):
        response: Spawn.Response = future.result()
        if response.name != "":
            self.get_logger().info(f"Spawned turtle: {response.name}")
        new_turtle = Turtle()
        new_turtle.name = response.name
        new_turtle.x = request.x
        new_turtle.y = request.y
        new_turtle.theta = request.theta
        self.alive_turts.append(new_turtle)
        self.pub_alive_turtles()
    def call_kill_service(self, turtle_name):
        while not self.kill_client_.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')

        request = Kill.Request()
        request.name = turtle_name
        future = self.kill_client_.call_async(request)
        future.add_done_callback(
            partial(self.callback_kill_service, turtle_name=turtle_name))
    def callback_kill_service(self, future, turtle_name):
        response: Kill.Response = future.result()
        self.get_logger().info(f"Killed turtle: {turtle_name}")
        self.alive_turts = [t for t in self.alive_turts if t.name != turtle_name]
        self.pub_alive_turtles()
def main(args=None):
    rclpy.init(args=args)
    node = TurtleSpawnerNode() # MODIFY NAME
  
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == "__main__":
    main()