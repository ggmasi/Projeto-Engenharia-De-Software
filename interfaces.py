#Arquivo que cria classes abstratas
from abc import ABC, abstractmethod
from datetime import datetime

class Observer(ABC):
    @abstractmethod
    def update(self, data_hora: datetime):
        raise NotImplementedError("Subclasses devem implementar o método update")

class Subject(ABC):
    @abstractmethod
    def add_aluno(self, aluno: Observer):
        raise NotImplementedError("Subclasses devem implementar o método add_aluno")

    @abstractmethod
    def remove_aluno(self, aluno: Observer):
        raise NotImplementedError("Subclasses devem implementar o método remove_aluno")

    @abstractmethod
    def notificar(self):
        raise NotImplementedError("Subclasses devem implementar o método notificar")
    