<?php

declare(strict_types=1);

namespace App\Module\Shipping\Infrastructure\Mail;

use App\Module\Shipping\Domain\Event\OrderShipped;
use Symfony\Component\EventDispatcher\Attribute\AsEventListener;
use Symfony\Component\HttpKernel\KernelEvents;

#[AsEventListener(event: OrderShipped::class, method: 'queue')]
#[AsEventListener(event: KernelEvents::TERMINATE, method: 'sendQueued')]
final class TrackingMailListener
{
    /** @var list<OrderShipped> */
    private array $queue = [];

    public function __construct(private readonly TrackingMailer $mailer)
    {
    }

    public function queue(OrderShipped $event): void
    {
        $this->queue[] = $event;
    }

    public function sendQueued(): void
    {
        $queue = $this->queue;
        $this->queue = [];

        foreach ($queue as $event) {
            $this->mailer->send(orderId: $event->orderId, trackingCode: $event->trackingCode);
        }
    }
}
