<?php

declare(strict_types=1);

namespace App\Module\Billing\Application;

use App\Module\Billing\Domain\Event\RefundIssued;
use App\Module\Billing\Domain\Refund;
use App\Module\Billing\Domain\RefundRepository;
use App\Module\Shared\Application\EventBus;

final readonly class IssueRefundHandler
{
    public function __construct(
        private RefundRepository $refunds,
        private EventBus $events,
    ) {
    }

    public function __invoke(IssueRefund $command): void
    {
        $this->refunds->save(new Refund(orderId: $command->orderId, amount: $command->amount));

        $this->events->publish(new RefundIssued(
            orderId: $command->orderId,
            amountInCents: $command->amount->cents,
            currency: $command->amount->currency,
        ));
    }
}
